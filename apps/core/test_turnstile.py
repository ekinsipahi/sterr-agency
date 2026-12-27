"""The bot check (turnstile.py): when it is on, what it accepts, and that no form does anything without it."""
import os
import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.html import escape
from django.utils.http import urlsafe_base64_encode

from apps.dental.languages import CONTENT as DENTAL
from apps.dental.models import DentalInquiry
from apps.growth.content import UI
from apps.growth.models import AccountActivity, AgencySubscription, Customer
from apps.intl.content import CONTENT as INTL
from apps.intl.models import IntlLead
from apps.leads.models import Lead

from . import turnstile
from .testing import PAY_URL, stripe_mock

ON = dict(TURNSTILE_SITE_KEY="0x4AAA-site", TURNSTILE_SECRET_KEY="0x4AAA-secret", SITE_URL="https://sterragency.com")
OFF = dict(TURNSTILE_SITE_KEY="", TURNSTILE_SECRET_KEY="")
TEST_KEYS = dict(TURNSTILE_SITE_KEY="1x00000000000000000000AA", TURNSTILE_SECRET_KEY="1x0000000000000000000000000000000AA")
HOST = "https://challenges.cloudflare.com"


def cloudflare(success=True, action="order", hostname="sterragency.com", **extra):
    """The answer of siteverify, as it is asked with requests.post."""
    answer = {"success": success, "action": action, "hostname": hostname, "error-codes": [], **extra}
    return mock.patch("apps.core.turnstile.requests.post", return_value=mock.Mock(json=mock.Mock(return_value=answer)))


class KeyTests(SimpleTestCase):
    def key(self, debug=False, **keys):
        with override_settings(DEBUG=debug, **keys):
            return turnstile.site_key()

    def test_on_with_both_keys_only(self):
        self.assertEqual(self.key(**ON), "0x4AAA-site")
        self.assertEqual(self.key(**OFF), "")
        for missing in OFF:
            self.assertEqual(self.key(**{**ON, missing: ""}), "")

    def test_debug_counts_the_public_test_keys_only_and_the_live_site_never_does(self):
        self.assertEqual(self.key(debug=True, **ON), "")
        self.assertEqual(self.key(debug=True, **TEST_KEYS), TEST_KEYS["TURNSTILE_SITE_KEY"])
        self.assertEqual(self.key(**TEST_KEYS), "")
        self.assertEqual(self.key(**{**ON, "TURNSTILE_SECRET_KEY": TEST_KEYS["TURNSTILE_SECRET_KEY"]}), "")

    def test_the_log_says_it_loud_when_the_check_is_off(self):
        for keys, words in ((OFF, "TURNSTILE_SITE_KEY and TURNSTILE_SECRET_KEY not set"), ({**ON, "TURNSTILE_SECRET_KEY": ""}, "TURNSTILE_SECRET_KEY not set"),
                            (TEST_KEYS, "test key")):
            with override_settings(DEBUG=False, **keys), self.assertLogs("apps.core.turnstile", "ERROR") as logs:
                turnstile.announce()
            self.assertEqual(len(logs.output), 1)
            self.assertIn("NO BOT CHECK ON THE FORMS", logs.output[0])
            self.assertIn(words, logs.output[0])
        with override_settings(DEBUG=False, **ON), self.assertNoLogs("apps.core.turnstile", "WARNING"):
            turnstile.announce()

    def test_the_server_says_it_once_at_its_start(self):
        env = {**os.environ, "DEBUG": "True", **OFF}
        start = subprocess.run([sys.executable, "-c", "import config.wsgi"], cwd=settings.BASE_DIR, env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual(start.returncode, 0, start.stderr)
        self.assertEqual((start.stdout + start.stderr).count("NO BOT CHECK ON THE FORMS"), 1)

    def test_the_names_stand_in_the_deploy_files_without_values(self):
        example = Path(settings.BASE_DIR, ".env.example").read_text(encoding="utf-8")
        deploy = Path(settings.BASE_DIR, "render.yaml").read_text(encoding="utf-8")
        for name in OFF:
            self.assertRegex(example, rf"(?m)^{name}=$")
            self.assertRegex(deploy, rf"- key: {name}\n\s+sync: false\n")


@override_settings(DEBUG=False, **ON)
class AnswerTests(SimpleTestCase):
    def ask(self, token="tok", action="order"):
        return turnstile.passed(RequestFactory().post("/", {turnstile.FIELD: token} if token is not None else {}), action)

    def test_an_accepted_token_passes(self):
        with cloudflare() as post:
            self.assertTrue(self.ask())
        self.assertEqual(post.call_args.args, (f"{HOST}/turnstile/v0/siteverify",))
        data = post.call_args.kwargs["data"]
        self.assertEqual((data["secret"], data["response"]), ("0x4AAA-secret", "tok"))
        self.assertTrue(0 < post.call_args.kwargs["timeout"] <= 10)
        with cloudflare(hostname="www.sterragency.com"):
            self.assertTrue(self.ask())

    def test_nothing_else_does(self):
        for answer in (dict(success=False, **{"error-codes": ["timeout-or-duplicate"]}), dict(success="true"), dict(action="login"), dict(action=None),
                       dict(hostname="evil.example"), dict(hostname="sterragency.com.evil.example"), dict(hostname=None)):
            with self.subTest(answer=answer), cloudflare(**answer), self.assertLogs("apps.core.turnstile", "WARNING"):
                self.assertFalse(self.ask())

    def test_a_missing_or_endless_token_is_not_even_asked_about(self):
        with cloudflare() as post, self.assertLogs("apps.core.turnstile", "WARNING"):
            for token in (None, "", "x" * 2049):
                self.assertFalse(self.ask(token))
            post.assert_not_called()
            self.assertTrue(self.ask("x" * 2048))

    def test_no_answer_is_a_no_after_one_more_try(self):
        broken = mock.Mock(json=mock.Mock(side_effect=ValueError("no JSON")))
        for trouble in (dict(side_effect=requests.Timeout()), dict(return_value=broken), dict(return_value=mock.Mock(json=mock.Mock(return_value=[]))),
                        dict(return_value=mock.Mock(json=mock.Mock(return_value={"success": False, "error-codes": ["internal-error"]})))):
            with mock.patch("apps.core.turnstile.requests.post", **trouble) as post, self.assertLogs("apps.core.turnstile", "ERROR") as logs:
                self.assertFalse(self.ask())
            self.assertEqual(post.call_count, 2)
            self.assertEqual(len({call.kwargs["data"]["idempotency_key"] for call in post.call_args_list}), 1)   # one question, asked twice
            self.assertIn("CANNOT BE REACHED", " ".join(logs.output))

    def test_a_wrong_secret_is_shouted_about(self):
        with cloudflare(False, **{"error-codes": ["invalid-input-secret"]}), self.assertLogs("apps.core.turnstile", "ERROR") as logs:
            self.assertFalse(self.ask())
        self.assertIn("TURNSTILE_SECRET_KEY IS WRONG", logs.output[0])
        self.assertNotIn("0x4AAA", " ".join(logs.output))

    def test_off_means_off(self):
        with override_settings(**OFF), cloudflare() as post:
            self.assertTrue(self.ask(None))
        post.assert_not_called()

    def test_a_test_key_knows_neither_host_nor_action(self):
        with override_settings(DEBUG=True, **TEST_KEYS), cloudflare(hostname="example.com", action=""):
            self.assertTrue(self.ask("XXXX.DUMMY.TOKEN.XXXX"))


@override_settings(DEBUG=False, GROWTH_PAYMENTS=True, STRIPE_SECRET_KEY="sk_test_x", GROWTH_VERIFY_EMAIL=True, LEAD_NOTIFY_EMAILS=["owner@example.com"],
                   EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", **ON)
class FormTests(TestCase):
    """Every form that can lead to a payment, an account, a sign-in, an email or a lead."""

    ORDER = {"lang": "en", "page": "main", "platform": "instagram", "plan": "rising", "handle": "@brand", "location": "Rome", "phone": "+441234567890",
             "consent": "on"}
    NEW = {"email": "new@example.com", "password": "pass-word-1"}
    PERSON = {"name": "Anna", "email": "anna@example.com", "phone": "+49 151 2345678", "country": "Germany", "consent": "on"}
    BUSINESS = {"sector": "ozel-ders", "goal": "musteri", "budget": "100-250", "has_content": "yok", "timeline": "hemen", "name": "Ayşe", "phone": "05410000000",
                "email": "ayse@example.com", "kvkk": "on"}

    def setUp(self):
        self.owner = get_user_model().objects.create_user("me@example.com", "me@example.com", "pass-word-1")
        Customer.objects.create(user=self.owner, email_verified=True)
        fields = dict(user=self.owner, email=self.owner.email, location="Rome", plan="rising", amount="149.99")
        self.saved = AgencySubscription.objects.create(handle="saved", **fields)
        AgencySubscription.objects.create(handle="paid", status="active", stripe_customer_id="cus_1", **fields)

    def forms(self):
        """action: (signed in, address, fields, the language and the page of the answer when it is refused)"""
        self.owner.refresh_from_db()
        new_password = reverse("growth:reset_confirm", args=[urlsafe_base64_encode(force_bytes(self.owner.pk)), default_token_generator.make_token(self.owner)])
        return {
            "order": (False, reverse("growth:order"), {**self.ORDER, **self.NEW}, "en", None),
            "signup": (False, reverse("growth:signup") + "?lang=de", {**self.NEW, "email": "newer@example.com", "consent": "on"}, "de", None),
            "login": (False, reverse("growth:login") + "?lang=fr", {"email": "me@example.com", "password": "pass-word-1"}, "fr", None),
            "reset": (False, reverse("growth:reset") + "?lang=tr", {"email": "me@example.com"}, "tr", None),
            "reset_confirm": (False, new_password + "?lang=en", {"password": "other-word-2"}, "en", None),
            "resend": (True, reverse("growth:verify_again"), {"lang": "en"}, "en", "/account/?lang=en&error=bot"),
            "pay": (True, reverse("growth:pay", args=[self.saved.pk]), {"lang": "en"}, "en", "/account/?lang=en&error=bot"),
            "billing": (True, reverse("growth:billing"), {"lang": "en"}, "en", "/account/?lang=en&error=bot"),
            "plan": (True, reverse("intl:checkout"), {"plan": "momentum", "currency": "usd", "back": "/"}, "en", "/?error=bot#pricing"),
            "contact": (False, reverse("intl:send"), {**self.PERSON, "lang": "en", "page_key": "home", "interest": "sosyal-medya-ajansi"}, "en", None),
            "dental": (False, reverse("dental:send"), {**self.PERSON, "lang": "en", "page": "hub", "kind": "patient"}, "en", None),
            "lead": (False, reverse("leads:submit"), self.BUSINESS, "tr", None),
        }

    def state(self):
        return ([model.objects.count() for model in (get_user_model(), Customer, AgencySubscription, AccountActivity, Lead, IntlLead, DentalInquiry)],
                len(mail.outbox), self.client.session.get("_auth_user_id"), get_user_model().objects.get(pk=self.owner.pk).password)

    def test_no_accepted_token_nothing_happens(self):
        for action, (signed_in, path, fields, code, back) in self.forms().items():
            for token, answer in (("", {}), ("stolen", dict(success=False)), ("from another form", dict(action="other"))):
                with self.subTest(form=action, token=token):
                    cache.clear()
                    self.client.logout()
                    if signed_in:
                        self.client.force_login(self.owner)
                    before = self.state()
                    with cloudflare(**{"action": action, **answer}) as post, stripe_mock() as stripe:
                        r = self.client.post(path, {**fields, turnstile.FIELD: token})
                        self.assertEqual(post.call_count, 1 if token else 0)
                        stripe.assert_not_called()
                        self.assertEqual(self.state(), before)
                        if back:
                            self.assertEqual(r["Location"].replace("https://sterragency.com", ""), back)
                            r = self.client.get(back.split("#")[0])
                        self.assertContains(r, escape(UI[code]["err_bot"]), status_code=200 if back else 400)

    def test_an_accepted_token_goes_through(self):
        for action in self.forms():
            with self.subTest(form=action):
                signed_in, path, fields, _, _ = self.forms()[action]   # a link for a new password lasts until the next sign-in
                cache.clear()
                self.client.logout()
                if signed_in:
                    self.client.force_login(self.owner)
                before = self.state()
                with cloudflare(action=action) as post, stripe_mock():
                    r = self.client.post(path, {**fields, turnstile.FIELD: "good"})
                self.assertEqual(post.call_count, 1)
                self.assertNotIn("error=", r.get("Location", ""))
                self.assertEqual(r.status_code, {"reset": 200, "pay": 303, "billing": 303, "plan": 303}.get(action, 302))
                self.assertTrue(self.state() != before or action == "billing")

    def test_every_language_of_the_forms_has_the_sentence(self):
        for code in {*DENTAL, *INTL, "tr"}:
            self.assertTrue(UI[code]["err_bot"], code)

    def test_continue_with_google_is_checked_on_the_order_form(self):
        order = {**self.ORDER, "via": "google"}
        with override_settings(GOOGLE_OAUTH_CLIENT_ID="id", GOOGLE_OAUTH_CLIENT_SECRET="secret"), cloudflare(action="order"):
            self.assertEqual(self.client.post(reverse("growth:order"), order).status_code, 400)
            self.assertNotIn("google_order", self.client.session)
            r = self.client.post(reverse("growth:order"), {**order, turnstile.FIELD: "good"})
            self.assertTrue(r["Location"].startswith(reverse("growth:google")))

    def test_without_the_keys_the_shop_sells_as_before(self):
        self.client.force_login(self.owner)
        with override_settings(**OFF), cloudflare() as post, stripe_mock():
            self.assertEqual(self.client.post(reverse("growth:order"), self.ORDER)["Location"], PAY_URL)
            self.assertEqual(self.client.post(reverse("intl:checkout"), {"plan": "spark", "currency": "usd", "back": "/"})["Location"], PAY_URL)
        post.assert_not_called()

    def test_nobody_is_kept_from_signing_out(self):
        self.client.force_login(self.owner)
        with cloudflare() as post:
            self.client.post(reverse("growth:logout"))
        post.assert_not_called()
        self.assertNotIn("_auth_user_id", self.client.session)


class PageTests(TestCase):
    """The widget in the pages."""

    FREE = {"growth:logout", "growth:resume", ""}   # "" is the cancel page: ending something always works

    def test_every_form_has_the_check(self):
        """A new form has to say what it does here, or have the check."""
        root = Path(settings.BASE_DIR, "templates")
        found, without = 0, set()
        for page in root.rglob("*.html"):
            if "admin" in page.parts:
                continue
            for tag, body in re.findall(r'(<form\b[^>]*method="post".*?>)(.*?)</form>', page.read_text(encoding="utf-8"), re.S):
                found += 1
                if "partials/bot_check.html" not in body:
                    target = re.search(r"{% url '([\w:]+)'", tag)
                    without.add(target.group(1) if target else "")
        self.assertGreater(found, 10)
        self.assertEqual(without, self.FREE)

    def test_the_widget_stands_in_the_forms_with_the_keys_only(self):
        pages = {"/en/instagram-followers/": ["order"], "/account/login/?lang=en": ["login"], "/account/signup/?lang=en": ["signup"], "/account/password/?lang=en": ["reset"],
                 "/": ["plan"] * 3 + ["contact"], "/en/websites-for-plumbers-and-electricians/": ["plan", "contact"], "/dental-tourism/": ["dental"], "/basvuru/": ["lead"],
                 "/gizlilik-politikasi/": []}
        for keys in (ON, OFF):
            with override_settings(DEBUG=False, GROWTH_PAYMENTS=True, STRIPE_SECRET_KEY="sk_test_x", **keys):
                for path, actions in pages.items():
                    with self.subTest(path=path, on=keys is ON):
                        html = self.client.get(path).content.decode()
                        self.assertEqual(re.findall(r'data-bot-check="0x4AAA-site" data-action="(\w+)"', html), actions if keys is ON else [])
                        self.assertNotIn("0x4AAA-secret", html)
                        self.assertNotIn(HOST, html)   # loaded by site.js, once somebody touches a form

    def test_login_and_signup_show_it_from_the_start(self):
        with override_settings(DEBUG=False, **ON):
            for path, seen in (("login", 1), ("signup", 1), ("password", 0)):
                self.assertEqual(self.client.get(f"/account/{path}/?lang=en").content.decode().count(" data-bot-show"), seen, path)

    def test_a_content_policy_would_have_to_allow_cloudflare(self):
        """The site sends no Content-Security-Policy. One that is added later must let the widget through."""
        html = self.client.get("/account/login/?lang=en")
        self.assertNotIn("http-equiv=\"content-security-policy\"", html.content.decode().lower())
        for name in ("Content-Security-Policy", "Content-Security-Policy-Report-Only"):
            policy = dict(part.split(None, 1) for part in html.get(name, "").split(";") if len(part.split()) > 1)
            for directive in ("script-src", "frame-src", "connect-src") if policy else ():
                self.assertIn(HOST, policy.get(directive, policy.get("default-src", HOST)), directive)

    def test_the_privacy_texts_name_the_check_while_it_is_on(self):
        for path in (reverse("core:privacy"), reverse("core:kvkk")):
            with override_settings(DEBUG=False, **ON):
                self.assertContains(self.client.get(path), "Cloudflare Turnstile", count=1)
            with override_settings(**OFF):
                self.assertNotContains(self.client.get(path), "Turnstile")
