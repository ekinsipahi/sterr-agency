"""The door to Stripe (gate.py): who gets a payment page, how often, and after how many refused cards."""
import re
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import stripe
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import mail, signing
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.test import Client, RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import get_resolver, resolve, reverse
from django.utils import timezone
from django.utils.html import escape

from apps.core.testing import PAY_URL, stripe_mock
from apps.intl.checkout import create_session
from apps.seo.services import CLUSTERS

from . import billing, evidence, gate
from .constants import SITE_KEY
from .content import UI
from .models import AccountActivity, AgencySubscription, Customer
from .tests import STRIPE_ON, FreshCache, order_data
from .views import VERIFY_SALT, verify_link

PLAN = {"plan": "momentum", "currency": "usd", "back": "/"}


def views_of_the_site(number):
    """{view: an address of it} for every view of the site, the admin aside; `number` where an address asks for one."""
    found = {}

    def address(route):
        route = re.sub(r"\(\?P<(\w+)>[^)]*\)", lambda m: "en" if m[1] == "lang" else "x", route)
        route = re.sub(r"\(\?:|\)\?|[\^$]", "", route)   # with every part that may be left out
        route = re.sub(r"<int:\w+>", str(number), route.replace("<cluster:cluster>", CLUSTERS[0].slug))
        return "/" + re.sub(r"<\w+:\w+>", "x", route)

    def walk(patterns, prefix=""):
        for p in patterns:
            route = prefix + str(p.pattern)
            if hasattr(p, "url_patterns"):
                if not route.startswith("admin"):
                    walk(p.url_patterns, route)
            elif p.callback not in found:
                found[p.callback] = address(route)
    walk(get_resolver().url_patterns)
    return found


class Doorway(FreshCache, TestCase):
    """An account, a saved package and the ways to Stripe for the tests below."""

    def account(self, email="me@example.com", confirmed=True):
        user = get_user_model().objects.create_user(email, email, "pass-word-1")
        Customer.objects.create(user=user, email_verified=confirmed)
        return user

    def package(self, user, handle="brand", **extra):
        return AgencySubscription.objects.create(user=user, email=user.email, handle=handle, location="Rome", plan="rising",
                                                 amount="149.99", **extra)

    def start(self, sub, client=None, **meta):
        """'Start now' in the account."""
        return (client or self.client).post(reverse("growth:pay", args=[sub.pk]), {"lang": "en"}, **meta)

    def ways(self, sub):
        """Every way that can end on a Stripe page: name -> the request, for a client."""
        order = order_data(plan="pro")
        return {
            "order form": lambda c: c.post(reverse("growth:order"), order),
            "order form, continue with Google": lambda c: c.post(reverse("growth:order"), {**order, "via": "google"}),
            "back from Google without having been there": lambda c: c.get(reverse("growth:google_complete") + "?state=x&code=y"),
            "start now in the account": lambda c: self.start(sub, c),
            "link of the confirmation email, made up": lambda c: c.get(reverse("growth:verify", args=["made:up:link"])),
            "billing page": lambda c: c.post(reverse("growth:billing"), {"lang": "en"}),
            "website plan": lambda c: c.post(reverse("intl:checkout"), {"plan": "momentum", "currency": "usd", "back": "/"}),
            "website plan, after signing in": lambda c: c.get(reverse("intl:checkout")),
            "back from Stripe": lambda c: c.get(f"{reverse('growth:success')}?lang=en&platform=instagram&sub={sub.pk}&session_id=cs_1"),
        }


@override_settings(**STRIPE_ON, GOOGLE_OAUTH_CLIENT_ID="id", GOOGLE_OAUTH_CLIENT_SECRET="secret")
class NoWayWithoutAnAccountTests(Doorway):
    def setUp(self):
        super().setUp()
        self.owner = self.account("owner-of-the-package@example.com")
        self.sub = self.package(self.owner, stripe_customer_id="cus_1")

    def test_a_visitor_without_an_account_never_reaches_stripe(self):
        for verify in (True, False):
            for name, way in self.ways(self.sub).items():
                if not verify and name == "order form":
                    continue   # opens the account itself and signs it in: test_without_the_confirmation...
                with self.subTest(way=name, confirmation=verify), override_settings(GROWTH_VERIFY_EMAIL=verify), stripe_mock() as asked:
                    cache.clear()
                    r = way(Client())
                    self.assertNotIn("stripe.com", r.get("Location", ""))
                    asked.assert_not_called()
        self.assertFalse(AccountActivity.objects.filter(kind=gate.KIND).exists())

    @override_settings(GROWTH_VERIFY_EMAIL=True)
    def test_no_view_of_the_whole_site_asks_stripe_for_a_stranger(self):
        """Also the ones nobody thought of: every view, opened and sent the fields of both things we sell."""
        website = {"plan": "momentum", "currency": "usd", "back": "/", "sub": self.sub.pk}
        views = views_of_the_site(self.sub.pk)
        self.assertGreater(len(views), 40)
        for view, path in views.items():
            self.assertIs(resolve(path).func, view, path)
        for name in ("growth.views.order", "growth.accounts.pay", "growth.accounts.billing_portal", "growth.accounts.verify",
                     "growth.accounts.google_complete", "growth.views.success", "intl.views.checkout"):
            self.assertIn(f"apps.{name}", {f"{v.__module__}.{v.__name__}" for v in views})
        with stripe_mock() as asked, mock.patch("apps.intl.pricing.requests.get", side_effect=OSError), \
                mock.patch("apps.growth.accounts.requests.post", side_effect=AssertionError("asked Google")):
            for view, path in views.items():
                for send, fields in (("get", website), ("post", website), ("post", order_data())):
                    cache.clear()
                    client = Client(raise_request_exception=False)
                    getattr(client, send)(path, fields, HTTP_CF_CONNECTING_IP="203.0.113.9")
                    with self.subTest(path=path, method=send):
                        asked.assert_not_called()

    def test_an_unconfirmed_address_gets_an_email_and_no_payment_page(self):
        user = self.account(confirmed=False)
        mine = self.package(user, stripe_customer_id="cus_2")
        self.client.force_login(user)
        for name in ("order form", "start now in the account", "billing page", "website plan"):
            with self.subTest(way=name), stripe_mock() as asked:
                r = self.ways(mine)[name](self.client)
                self.assertEqual(r["Location"].split("?")[0], reverse("growth:account"))
                self.assertIn("verify=sent", r["Location"])
                self.assertEqual(mail.outbox[-1].to, [user.email])
                asked.assert_not_called()

    @override_settings(GROWTH_VERIFY_EMAIL=False)
    def test_without_the_confirmation_a_signed_in_account_is_enough(self):
        with stripe_mock():
            r = self.client.post(reverse("growth:order"), order_data())   # opens the account and signs it in
            self.assertEqual((r.status_code, r["Location"]), (303, PAY_URL))
            self.assertEqual(self.client.session["_auth_user_id"], str(get_user_model().objects.get(email="buyer@example.com").pk))
            r = self.client.post(reverse("intl:checkout"), PLAN)
            self.assertEqual((r.status_code, r["Location"]), (303, PAY_URL))

    def test_a_closed_account_gets_nowhere_with_its_old_link(self):
        user = self.account(confirmed=False)
        link = verify_link(user, self.package(user)).replace(settings.SITE_URL, "")
        get_user_model().objects.filter(pk=user.pk).update(is_active=False)
        with stripe_mock() as asked:
            self.assertIn("verify=invalid", self.client.get(link)["Location"])
            asked.assert_not_called()
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_the_door_itself_lets_nobody_else_in(self):
        request = RequestFactory().post("/")
        for user in (SimpleNamespace(is_authenticated=False), self.account(confirmed=False)):
            request.user = user
            with self.assertRaises(PermissionDenied):
                gate.payment_page(request, mock.Mock(side_effect=AssertionError("opened")))


class OnePlaceTests(SimpleTestCase):
    def test_payment_pages_are_opened_in_one_place(self):
        """A new way to Stripe has to come through billing.open_session, and billing.open_session through the gate."""
        code = {p.relative_to(settings.BASE_DIR).as_posix(): p.read_text(encoding="utf-8")
                for p in Path(settings.BASE_DIR, "apps").rglob("*.py") if not re.search(r"(^|/)(tests?|test_\w+|testing)\.py$", p.as_posix())}

        def having(pattern):
            return {(name, m) for name, text in code.items() for m in re.findall(pattern, text)}

        self.assertEqual(having(r"\w+\.[Ss]essions?\.create|[Pp]ayment_?[Ll]inks?\.create|_?[Ii]ntents?\.create"),
                         {("apps/growth/billing.py", "checkout.sessions.create"), ("apps/growth/billing.py", "billing_portal.sessions.create")})
        self.assertEqual({name for name, _ in having(r"(?<!def )\bopen_session\(")}, {"apps/growth/billing.py", "apps/intl/checkout.py"})
        self.assertEqual({name for name, _ in having(r"(?<!def )\b(?:create_checkout|create_session)\(")},
                         {"apps/growth/views.py", "apps/intl/checkout.py"})
        for name in ("apps/growth/views.py", "apps/intl/checkout.py"):
            self.assertEqual(code[name].count("gate.payment_page(request, "), 1)


@override_settings(**STRIPE_ON, GROWTH_VERIFY_EMAIL=True)
class LimitTests(Doorway):
    def setUp(self):
        super().setUp()
        self.user = self.account()
        self.sub = self.package(self.user)
        self.client.force_login(self.user)

    def refused(self, response, why="rate"):
        self.assertEqual(response["Location"], f"{reverse('growth:account')}?lang=en&error={why}")
        return self.client.get(response["Location"]).content.decode()

    def opened(self, user, ago=timedelta(0), ip="198.51.100.1", site=SITE_KEY, times=1):
        for _ in range(times):
            page = AccountActivity.objects.create(user=user, kind=gate.KIND, ip=ip, site=site)
            AccountActivity.objects.filter(pk=page.pk).update(at=timezone.now() - ago)

    def test_four_pages_an_hour_for_an_account_also_after_a_restart(self):
        with stripe_mock() as asked:
            for _ in range(4):
                self.assertEqual(self.start(self.sub)["Location"], PAY_URL)
            cache.clear()   # what a restart forgets
            html = self.refused(self.start(self.sub, HTTP_CF_CONNECTING_IP="203.0.113.77"))
            self.assertEqual(asked.return_value.v1.checkout.sessions.create.call_count, 4)
        self.assertIn(UI["en"]["err_rate"], html)
        self.assertEqual(AccountActivity.objects.filter(kind=gate.KIND).count(), 4)   # the refused one was no page
        AccountActivity.objects.filter(kind=gate.KIND).update(at=timezone.now() - timedelta(minutes=61))
        with stripe_mock():
            self.assertEqual(self.start(self.sub)["Location"], PAY_URL)

    def test_eight_pages_a_day_for_an_account(self):
        self.opened(self.user, timedelta(hours=5), times=8)
        with stripe_mock():
            self.refused(self.start(self.sub))
            AccountActivity.objects.filter(kind=gate.KIND).update(at=timezone.now() - timedelta(hours=25))
            self.assertEqual(self.start(self.sub)["Location"], PAY_URL)

    def test_six_pages_an_hour_for_an_address_whatever_the_account(self):
        for n, ip in enumerate(["2001:db8:1:2::1", "2001:db8:1:2::2", "2001:db8:1:2:9::3"] * 2):
            self.opened(self.account(f"{n}@example.com"), timedelta(minutes=30), ip=ip)
        with stripe_mock():
            self.refused(self.start(self.sub, HTTP_CF_CONNECTING_IP="2001:db8:1:2:ffff::4"))   # one connection, a new address
            self.assertEqual(self.start(self.sub, HTTP_CF_CONNECTING_IP="2001:db8:1:3::4")["Location"], PAY_URL)

    def test_the_whole_site_has_a_ceiling_far_above_a_good_day(self):
        self.assertGreaterEqual(gate.SITE_PER_HOUR, 60)
        with mock.patch.object(gate, "SITE_PER_HOUR", 10), stripe_mock():
            for n in range(10):
                self.opened(self.account(f"{n}@example.com"), timedelta(minutes=30), ip=f"198.51.100.{n}")
            with self.assertLogs("apps.growth.gate", "ERROR") as logs:
                html = self.refused(self.start(self.sub), "payment")
        self.assertIn("PAYMENT PAGES CLOSED FOR NOW", logs.output[0])
        self.assertIn(escape(UI["en"]["err_payment"]), html)

    def test_only_pages_of_this_site_count(self):
        self.opened(self.user, times=8, site="other-site.example")
        with stripe_mock():
            self.assertEqual(self.start(self.sub)["Location"], PAY_URL)

    def test_a_page_stripe_did_not_open_is_not_counted(self):
        for error in (stripe.APIConnectionError("down"), RuntimeError("a mistake of ours")):
            with stripe_mock() as asked, self.assertLogs("apps.growth.gate", "ERROR"):
                asked.return_value.v1.checkout.sessions.create.side_effect = error
                for _ in range(5):
                    html = self.refused(self.start(self.sub), "payment")
            self.assertIn(escape(UI["en"]["err_payment"]), html)
        with stripe_mock():
            self.assertEqual(self.start(self.sub)["Location"], PAY_URL)

    def test_every_way_counts_together(self):
        order = order_data()
        del order["email"], order["password"]
        link = verify_link(self.user, self.sub).replace(settings.SITE_URL, "")
        with stripe_mock():
            for r in (self.client.post(reverse("growth:order"), order), self.start(self.sub), self.client.get(link),
                      self.client.post(reverse("intl:checkout"), PLAN)):
                self.assertEqual((r.status_code, r["Location"]), (303, PAY_URL))
            r = self.client.post(reverse("growth:order"), order)   # the form again, with the reason
            self.assertContains(r, UI["en"]["err_rate"], status_code=429)
            self.refused(self.start(self.sub))
            self.assertEqual(self.client.get(link)["Location"], f"{reverse('growth:account')}?lang=en&error=rate")
            r = self.client.post(reverse("intl:checkout"), PLAN)
            self.assertEqual(r["Location"], "/?error=rate#pricing")
            self.assertContains(self.client.get("/?error=rate"), UI["en"]["err_rate"])

    def test_the_reason_is_told_in_the_language_of_the_page(self):
        for code in UI:
            r = self.client.get(reverse("growth:account"), {"lang": code, "error": "cards"})
            self.assertContains(r, escape(UI[code]["err_cards"]))
        self.assertNotContains(self.client.get(reverse("growth:account") + "?lang=en&error=<b>"), "form-alert")

    def test_an_account_gets_ten_confirmation_emails_an_hour(self):
        user = self.account("new@example.com", confirmed=False)
        sub = self.package(user)
        self.client.force_login(user)
        for _ in range(12):
            self.assertIn("verify=sent", self.start(sub)["Location"])
        self.assertEqual(len(mail.outbox), gate.MAILS_PER_HOUR)

    def test_a_mail_program_that_looks_at_the_link_opens_nothing(self):
        user = self.account("new@example.com", confirmed=False)
        link = verify_link(user, self.package(user)).replace(settings.SITE_URL, "")
        self.client.logout()
        with stripe_mock() as asked:
            for _ in range(5):
                self.assertEqual(self.client.head(link).status_code, 200)
            asked.assert_not_called()
            self.assertNotIn("_auth_user_id", self.client.session)
            self.assertFalse(gate.confirmed(user))
            self.assertEqual(self.client.get(link)["Location"], PAY_URL)

    def test_nobody_guesses_passwords_on_the_order_form(self):
        self.client.logout()
        for n in range(8):
            r = self.client.post(reverse("growth:order"), order_data(email="me@example.com", password=f"guess-number-{n}"))
            self.assertContains(r, escape(UI["en"]["err_login"]), status_code=400)
        r = self.client.post(reverse("growth:order"), order_data(email="me@example.com", password="pass-word-1"))
        self.assertContains(r, UI["en"]["err_rate"], status_code=400)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_a_payment_page_stands_in_the_evidence_and_the_admin(self):
        with stripe_mock():
            self.start(self.sub, HTTP_CF_CONNECTING_IP="203.0.113.9")
        self.sub.refresh_from_db()
        self.assertIn("opened the payment page from IP 203.0.113.9", evidence.build(self.sub)["access_activity_log"])
        self.client.force_login(get_user_model().objects.create_superuser("boss", "boss@example.com", "x"))
        self.assertContains(self.client.get(reverse("admin:growth_accountactivity_changelist")), "Ödeme sayfası")
        page = AccountActivity.objects.get(kind=gate.KIND)
        self.assertContains(self.client.get(reverse("admin:growth_accountactivity_change", args=[page.pk])), "Ödeme sayfası")


@override_settings(**STRIPE_ON, GROWTH_VERIFY_EMAIL=True)
class CardTests(Doorway):
    """Refused cards add up for the account, on every Stripe customer it has."""

    def setUp(self):
        super().setUp()
        self.user = self.account()
        self.sub = self.package(self.user)
        self.client.force_login(self.user)
        self.marks = {"site": SITE_KEY, "account": str(self.user.pk), "for": "packages"}
        self.mine = SimpleNamespace(id="cus_mine", metadata=self.marks)

    def test_the_first_page_makes_the_customer_of_the_account(self):
        strangers = [SimpleNamespace(id="cus_other_site", metadata={}), SimpleNamespace(id="cus_other_account", metadata={**self.marks, "account": "0"})]
        with stripe_mock(customers=strangers, refused=9) as asked:
            self.assertEqual(self.start(self.sub)["Location"], PAY_URL)
            v1 = asked.return_value.v1
        self.assertEqual(v1.customers.create.call_args.kwargs["params"], {"email": self.user.email, "metadata": self.marks})
        params = v1.checkout.sessions.create.call_args.kwargs["params"]
        self.assertEqual((params["customer"], params["customer_update"]), ("cus_new", {"name": "auto", "address": "auto"}))
        self.assertNotIn("customer_email", params)   # Stripe takes one of the two

    def test_the_next_page_finds_it_again(self):
        with stripe_mock(customers=[SimpleNamespace(id="cus_other_site", metadata=None), self.mine], refused=2) as asked:
            self.assertEqual(self.start(self.sub)["Location"], PAY_URL)   # two refused cards happen to honest people
            v1 = asked.return_value.v1
        v1.customers.create.assert_not_called()
        self.assertEqual(v1.checkout.sessions.create.call_args.kwargs["params"]["customer"], "cus_mine")

    def test_three_refused_cards_close_the_door_for_a_day(self):
        with stripe_mock(customers=[self.mine], refused=3) as asked:
            r = self.start(self.sub)
            v1 = asked.return_value.v1
        self.assertEqual(r["Location"], f"{reverse('growth:account')}?lang=en&error=cards")
        self.assertContains(self.client.get(r["Location"]), "Several card payments were refused. Please try again in 24 hours")
        v1.checkout.sessions.create.assert_not_called()
        asked_for = v1.charges.list.call_args.kwargs["params"]
        self.assertEqual(asked_for["customer"], "cus_mine")
        self.assertAlmostEqual(asked_for["created"]["gte"], (timezone.now() - timedelta(hours=24)).timestamp(), delta=60)

    def test_cards_refused_for_a_website_plan_count_too(self):
        plan = SimpleNamespace(id="cus_plan", metadata={**self.marks, "for": "plan-usd"})
        with stripe_mock(customers=[plan], refused=2) as asked:
            self.assertEqual(self.start(self.sub)["Location"], PAY_URL)
            asked.return_value.v1.customers.create.assert_called_once()   # the packages get their own
        with stripe_mock(customers=[plan, self.mine], refused=2):   # two on each
            self.assertIn("error=cards", self.start(self.sub)["Location"])
            self.assertEqual(self.client.post(reverse("intl:checkout"), PLAN)["Location"], "/?error=cards#pricing")
        self.assertContains(self.client.get("/?error=cards"), UI["en"]["err_cards"])

    def test_the_order_form_says_it_too(self):
        order = order_data(platform="tiktok", lang="tr")
        del order["email"], order["password"]
        with stripe_mock(customers=[self.mine], refused=3):
            r = self.client.post(reverse("growth:order"), order)
        self.assertContains(r, "Birkaç kart ödemesi reddedildi. Lütfen 24 saat sonra tekrar deneyin", status_code=429)

    def test_a_paying_customer_keeps_the_customer_of_the_first_package(self):
        self.package(self.user, "first", status="active", stripe_customer_id="cus_paid")
        with stripe_mock(refused=3) as asked:
            self.assertIn("error=cards", self.start(self.sub)["Location"])
        with stripe_mock() as asked:
            self.assertEqual(self.start(self.sub)["Location"], PAY_URL)
            v1 = asked.return_value.v1
        v1.customers.create.assert_not_called()
        self.assertEqual(v1.checkout.sessions.create.call_args.kwargs["params"]["customer"], "cus_paid")

    def test_a_key_with_fewer_rights_goes_on_selling(self):
        with stripe_mock() as asked, self.assertLogs("apps.growth.billing", "ERROR"):
            v1 = asked.return_value.v1
            v1.customers.list.side_effect = stripe.PermissionError("not with this key")
            self.assertEqual(self.start(self.sub)["Location"], PAY_URL)
        params = v1.checkout.sessions.create.call_args.kwargs["params"]
        self.assertEqual(params["customer_email"], self.user.email)
        self.assertNotIn("customer", params)
        self.assertNotIn("customer_update", params)


@override_settings(**STRIPE_ON)
class SessionTests(Doorway):
    """What Stripe is asked for."""

    def setUp(self):
        super().setUp()
        self.user = self.account()
        self.sub = self.package(self.user)

    def sessions(self):
        """The Checkout parameters of an influencer package and of a website plan."""
        with stripe_mock() as asked:
            billing.create_checkout(self.sub, "https://s/ok", "https://s/cancel", note="Cancel any time.")
            create_session(self.user, PLAN)
            return [call.kwargs["params"] for call in asked.return_value.v1.checkout.sessions.create.call_args_list]

    def test_the_page_closes_after_45_minutes(self):
        for params in self.sessions():
            self.assertAlmostEqual(params["expires_at"], (timezone.now() + timedelta(minutes=45)).timestamp(), delta=60)
            self.assertIsInstance(params["expires_at"], int)

    def test_3d_secure_stays_as_it_was_until_the_setting_says_otherwise(self):
        def asked():
            return [p["payment_method_options"]["card"]["request_three_d_secure"] for p in self.sessions()]

        self.assertEqual(asked(), ["any", "automatic"])   # packages, website plans
        for value in billing.THREE_D_SECURE:
            with override_settings(STRIPE_3DS=value):
                self.assertEqual(asked(), [value, value])
        with override_settings(STRIPE_3DS="always"), self.assertLogs("apps.growth.billing", "ERROR"):
            self.assertEqual(asked(), ["any", "automatic"])

    def test_the_installed_library_knows_every_parameter(self):
        known = stripe.params.checkout.SessionCreateParams.__annotations__
        for params in self.sessions():
            self.assertEqual(params["mode"], "subscription")
            self.assertEqual(set(params) - set(known), set())
            # For one-time payments only: with a subscription Stripe refuses the whole session.
            self.assertFalse({"payment_intent_data", "customer_creation", "invoice_creation"} & set(params))

    def test_a_website_plan_has_a_stripe_customer_of_its_own(self):
        with stripe_mock() as asked:
            create_session(self.user, PLAN)
            create_session(self.user, {**PLAN, "plan": "trades", "currency": "gbp"})
            made = [c.kwargs["params"]["metadata"]["for"] for c in asked.return_value.v1.customers.create.call_args_list]
        self.assertEqual(made, ["plan-usd", "plan-gbp"])

    def test_an_old_confirmation_link_still_works(self):
        """Links sent before website plans had them carry no "p"."""
        token = signing.dumps({"u": self.user.pk, "e": self.user.email, "s": self.sub.pk}, salt=VERIFY_SALT)
        with stripe_mock():
            self.assertEqual(self.client.get(reverse("growth:verify", args=[token]))["Location"], PAY_URL)
