import re
from unittest import mock

from django.core import mail
from django.test import TestCase, override_settings
from django.utils.html import escape

from apps.core.google import closed
from apps.core.testing import closing
from apps.core.languages import INTL_CODES
from apps.growth.content import page_path as growth_path

from .content import CONTENT, PAGE_KEYS, SECTOR_KEYS, active_codes, alternates, page_path, resolve
from .models import FxRate, IntlLead, Market
from .pricing import fmt, nice_round, price_for


def shape(value):
    """The structure every language shares. A guide's "body" is free: English answers more searches there."""
    if isinstance(value, dict):
        return {k: "blocks" if k == "body" and isinstance(v, (list, tuple)) and v else shape(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [shape(v) for v in value]
    return type(value).__name__


def meta_pages(data):
    yield data["home"]
    yield data["sectors_index"]
    yield data["guides_index"]
    yield data["about"]
    for group in ("clusters", "sectors", "guides"):
        yield from data[group].values()


class ContentTests(TestCase):
    def test_fifteen_languages_same_structure_as_english(self):
        self.assertEqual(len(INTL_CODES), 15)
        reference = shape(CONTENT["en"])
        for code in INTL_CODES:
            with self.subTest(code=code):
                self.assertEqual(shape(CONTENT[code]), reference)

    def test_meta_lengths_and_unique_titles(self):
        titles = set()
        for code in INTL_CODES:
            for p in meta_pages(CONTENT[code]):
                with self.subTest(code=code, title=p["title"]):
                    self.assertLessEqual(len(p["title"]), 68)
                    self.assertLessEqual(len(p["description"].replace("{price}", "1.000 €")), 165)
                titles.add(p["title"])
        self.assertEqual(len(titles), 15 * 20)

    def test_urls_resolve_back_to_their_key(self):
        for code in INTL_CODES:
            for key in PAGE_KEYS:
                parts = page_path(code, key).strip("/").split("/")[1:]
                with self.subTest(code=code, key=key):
                    self.assertEqual(resolve(code, *parts), key)

    def test_alternates_cover_turkish_site_and_x_default(self):
        alts = dict(alternates("cluster:sosyal-medya-ajansi"))
        self.assertEqual(alts["tr"], "/sosyal-medya-ajansi/")
        self.assertEqual(alts["x-default"], alts["en"])
        self.assertEqual(set(alts), {"tr", "en", "x-default"})   # the public languages only

    def test_only_english_is_public_besides_turkish(self):
        self.assertEqual(active_codes(), ["en"])
        with override_settings(AGENCY_LANGS=["en", "de"]):
            self.assertEqual(active_codes(), ["en", "de"])
            self.assertEqual(set(dict(alternates("home"))), {"tr", "en", "de", "x-default"})


class PricingTests(TestCase):
    def test_rounding_and_format(self):
        self.assertEqual(nice_round(862), 860)
        self.assertEqual(nice_round(3694), 3700)
        self.assertEqual(fmt("de", 1600), "1.600 €")
        self.assertEqual(fmt("en", 1000), "$1,000")

    def test_market_price_uses_stored_rate(self):
        from django.core.cache import cache
        FxRate.objects.update_or_create(currency="PLN", defaults={"rate": 4})
        cache.clear()
        Market.objects.filter(pk="pl").update(usd_price=900)
        price = price_for("pl")
        self.assertEqual((price["amount"], price["currency"]), (3600, "PLN"))
        self.assertEqual(len(price["tiers"]), 3)

    def test_reduced_markets_seeded(self):
        self.assertEqual(Market.objects.get(pk="az").usd_price, 900)
        self.assertEqual(Market.objects.get(pk="de").usd_price, 1000)


class PageTests(TestCase):
    def test_public_pages_render(self):
        for code in active_codes():
            for key in PAGE_KEYS:
                url = page_path(code, key)
                with self.subTest(url=url):
                    r = self.client.get(url)
                    self.assertEqual(r.status_code, 200)
                    html = r.content.decode()
                    self.assertIn(f'<html lang="{code}"', html)
                    # tr, en, x-default; none on an industry page: its text is on the industries page (apps/core/google.py)
                    self.assertEqual(len(re.findall(r'<link rel="alternate" hreflang=', html)), 0 if closed(url) else 3)
                    self.assertNotIn("{price}", html)

    def test_the_industries_page_is_full_and_each_industry_has_its_page(self):
        """Each industry is a section of the industries page, in both languages. Its own page is open to Google again
        (2026-12-24) and the lists link to it; with the closing on they lead to the section."""
        from django.urls import reverse

        from apps.seo.sectors import SECTORS
        html = self.client.get(page_path("en", "sectors")).content.decode()
        for key in SECTOR_KEYS:
            s = CONTENT["en"]["sectors"][key]
            self.assertIn(f'id="{s["slug"]}"', html)
            self.assertIn(escape(s["lede"]), html)
            for question, answer in s["faqs"]:
                self.assertIn(escape(answer), html)
        first = CONTENT["en"]["sectors"][SECTOR_KEYS[0]]["slug"]
        self.assertIn(f'href="{page_path("en", f"sector:{SECTOR_KEYS[0]}")}"', self.client.get("/").content.decode())
        turkish = self.client.get("/sektorler/").content.decode()
        for s in SECTORS:
            self.assertIn(f'id="{s.slug}"', turkish)
            self.assertIn(escape(s.lede), turkish)
            self.assertIn(f'href="{reverse("seo:sector", args=[s.slug])}"', self.client.get("/hizmetler/").content.decode())
        with closing():
            self.assertIn(f'href="{page_path("en", "sectors")}#{first}"', self.client.get("/").content.decode())
            for s in SECTORS:
                self.assertIn(f'href="/sektorler/#{s.slug}"', self.client.get("/hizmetler/").content.decode())

    def test_retired_languages_redirect_to_the_english_page(self):
        retired = [code for code in INTL_CODES if code not in active_codes()]
        self.assertEqual(len(retired), 14)
        for code in retired:
            for key in PAGE_KEYS:
                url = page_path(code, key)
                with self.subTest(url=url):
                    r = self.client.get(url)
                    self.assertEqual(r.status_code, 301)
                    self.assertEqual(r["Location"], page_path("en", key))
        r = self.client.get(page_path("de", "home") + "?utm_source=x")
        self.assertEqual(r["Location"], "/?utm_source=x")

    def test_a_language_can_be_brought_back(self):
        """AGENCY_LANGS opens its pages, for people and for Google. With the closing on (apps/core/google.py), Google
        gets them only once the language is in google.OPEN_LANGS too."""
        with override_settings(AGENCY_LANGS=["en", "de"]):
            r = self.client.get(page_path("de", "cluster:sosyal-medya-ajansi"))
            self.assertEqual(r.status_code, 200)
            self.assertNotIn("X-Robots-Tag", r)
            self.assertEqual(re.findall(r'<link rel="alternate" hreflang="([^"]+)"', r.content.decode()).count("de"), 1)
            with closing():
                r = self.client.get(page_path("de", "cluster:sosyal-medya-ajansi"))
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r["X-Robots-Tag"], "googlebot: noindex")
                self.assertEqual(re.findall(r'<link rel="alternate" hreflang="([^"]+)"', r.content.decode()).count("de"), 0)

    def test_follower_pages_of_a_retired_language_do_not_link_to_its_agency_pages(self):
        from apps.growth.content import page_path as growth_path

        hub = growth_path("de", "main", "instagram")
        html = self.client.get(hub).content.decode()
        self.assertIn(f'<a href="{hub}" class="brand"', html)          # the logo stays in the language
        for key in PAGE_KEYS:
            self.assertNotIn(f'href="{page_path("de", key)}"', html)   # no link into a redirect
        english = self.client.get(growth_path("en", "main", "instagram")).content.decode()
        self.assertIn('<a href="/" class="brand"', english)
        self.assertIn(f'href="{page_path("en", "about")}"', english)

    def test_the_root_is_the_english_home_and_the_turkish_home_is_tr(self):
        html = self.client.get("/").content.decode()
        self.assertIn('<html lang="en"', html)
        self.assertIn('<link rel="canonical" href="https://sterragency.com/">', html)
        for code, url in (("en", "/"), ("tr", "/tr/"), ("x-default", "/")):
            self.assertIn(f'hreflang="{code}" href="https://sterragency.com{url}"', html)
        r = self.client.get("/en/?utm_source=x")
        self.assertEqual((r.status_code, r["Location"]), (301, "/?utm_source=x"))
        turkish = self.client.get("/tr/").content.decode()
        self.assertIn('<html lang="tr"', turkish)
        self.assertIn('<link rel="canonical" href="https://sterragency.com/tr/">', turkish)
        self.assertIn('"name":"Ana sayfa","item":"https://sterragency.com/tr/"', self.client.get("/rehber/").content.decode())
        self.assertEqual(self.client.get("/hizmetler/").status_code, 200)   # the other Turkish pages keep their addresses

    def test_company_data_stands_on_the_about_page_and_every_footer_links_to_it(self):
        about = {"en": "/en/about/", "tr": "/hakkimizda/"}
        for path in about.values():
            html = self.client.get(path).content.decode()
            self.assertIn('id="company"', html)
            self.assertIn("17591465", html)
        for path, lang in (("/", "en"), ("/tr/", "tr"), ("/paketler/", "tr"), ("/dental-tourism/", "en"), ("/dental-tourism/tr/", "tr"),
                           (growth_path("en", "main"), "en"), (growth_path("tr", "main", "tiktok"), "tr"), (growth_path("de", "main"), "en")):
            with self.subTest(path=path):
                response = self.client.get(path, follow=True)
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                self.assertIn(f'href="{about[lang]}#company"', html)
                for data in ("17591465", "Sterr Technologies", "Tornimäe", "legalName"):
                    self.assertNotIn(data, html)

    def test_unknown_slug_404(self):
        self.assertEqual(self.client.get("/de/nope/").status_code, 404)
        self.assertEqual(self.client.get("/de/branchen/nope/").status_code, 404)

    def test_turkish_pages_link_to_translations(self):
        html = self.client.get("/rehber/sosyal-medya-ajans-sozlesmesi/").content.decode()
        self.assertIn(f'hreflang="en" href="{page_path("en", "guide:sosyal-medya-ajans-sozlesmesi")}"', html.replace("https://sterragency.com", "").replace("http://localhost:8000", ""))
        self.assertIn(f'href="{page_path("en", "guide:sosyal-medya-ajans-sozlesmesi")}" hreflang="en"', html)
        self.assertNotIn('hreflang="de"', html)

    def test_sitemap_has_intl_pages(self):
        body = self.client.get("/sitemaps/agency.xml").content.decode()
        self.assertIn(f"{page_path('en', 'guide:sosyal-medya-ajans-sozlesmesi')}</loc>", body)
        self.assertEqual(body.count("<loc>"), len(PAGE_KEYS))                      # English only, with each industry's page
        with closing():     # the rule of 2026-12-22: the industries are one page
            self.assertEqual(self.client.get("/sitemaps/agency.xml").content.decode().count("<loc>"), len(PAGE_KEYS) - len(SECTOR_KEYS))
        for code in INTL_CODES:
            if code != "en":
                self.assertNotIn(f"/{code}/", body)                            # no retired language, in loc or hreflang


@override_settings(LEAD_NOTIFY_EMAILS=["owner@example.com"],
                   EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class LeadTests(TestCase):
    data = {"lang": "de", "page_key": "cluster:sosyal-medya-ajansi", "interest": "sosyal-medya-ajansi",
            "name": "Max Muster", "email": "max@example.com", "phone": "+49 151 2345678",
            "country": "Deutschland", "consent": "on"}

    def test_valid_lead(self):
        r = self.client.post("/intl/send/", self.data)
        self.assertRedirects(r, "/intl/thank-you/?lang=de", fetch_redirect_response=False)
        lead = IntlLead.objects.get()
        self.assertEqual(lead.usd_price, 1000)
        self.assertTrue(lead.quoted_price)
        self.assertEqual(mail.outbox[0].reply_to, ["max@example.com"])
        self.assertIn("intl_agency", self.client.get("/intl/thank-you/?lang=de").content.decode())

    def test_errors_in_page_language(self):
        r = self.client.post("/intl/send/", {**self.data, "email": "x", "consent": ""})
        self.assertEqual(r.status_code, 400)
        self.assertIn("gültige E-Mail-Adresse", r.content.decode())

    def test_fx_fetch_failure_keeps_fallback(self):
        from .pricing import refresh_rates
        with mock.patch("apps.intl.pricing.requests.get", side_effect=OSError):
            self.assertFalse(refresh_rates(force=True))
        self.assertTrue(price_for("sv")["display"])


class OfferTests(TestCase):
    """The website + customer acquisition pages (apps.intl.offers)."""

    def test_copy_is_clean_and_uses_its_keywords(self):
        from . import offers
        for code in offers.OFFER_LANGS:
            with self.subTest(code=code):
                self.assertEqual(offers.check(code, offers.lowest_price(code)), [])

    def test_english_plans_are_749_1499_2499(self):
        self.assertEqual(price_for("en")["tiers"], ["$749", "$1,499", "$2,499"])

    def test_pages_render_with_prices_form_hreflang_and_nav(self):
        from . import offers
        en = self.client.get(offers.path("en", "main")).content.decode()
        for snippet in ("$749", "$1,499", "$2,499", 'id="contact"', '"FAQPage"', '<link rel="canonical" href="https://sterragency.com/en/small-business-website-design/">',
                        'hreflang="tr" href="https://sterragency.com/web-sitesi-yaptirma/"', ">Websites</a>"):
            self.assertIn(snippet, en)
        tr = self.client.get(offers.path("tr", "main")).content.decode()
        for snippet in ('href="/basvuru/"', 'hreflang="en" href="https://sterragency.com/en/small-business-website-design/"', ">Web sitesi</a>"):
            self.assertIn(snippet, tr)
        for code in offers.OFFER_LANGS:
            for key in offers.PAGE_KEYS:
                self.assertEqual(self.client.get(offers.path(code, key)).status_code, 200)
        sitemap = self.client.get("/sitemaps/website.xml").content.decode()
        self.assertEqual(sitemap.count("<url>"), 9)      # five English, four Turkish
        with closing():     # the rule of 2026-12-22: the lead generation text is on the main page
            self.assertEqual(self.client.get("/sitemaps/website.xml").content.decode().count("<url>"), 7)
        trades = self.client.get(offers.path("en", "trades")).content.decode()
        self.assertIn('<span class="px" data-gbp="£599" data-usd="$749">£599</span>', trades)
        self.assertIn('data-cur="usd"', trades)
        self.assertNotIn('hreflang="tr"', trades.split("</head>")[0].replace('hreflang="tr" href="https://sterragency.com/tr/"', ""))


class CheckoutTests(TestCase):
    """'Start now' on the website plans: straight to Stripe (apps.intl.checkout)."""

    @override_settings(GROWTH_PAYMENTS=True, STRIPE_SECRET_KEY="sk_test_x")
    def test_start_now_opens_stripe_with_the_plan_price(self):
        from types import SimpleNamespace
        with mock.patch("apps.growth.billing._client") as client:
            create = client.return_value.v1.checkout.sessions.create
            create.return_value = SimpleNamespace(url="https://checkout.stripe.com/x")
            r = self.client.post("/intl/checkout/", {"plan": "momentum", "currency": "usd", "back": "/en/website-design-cost/"})
            self.assertEqual((r.status_code, r["Location"]), (303, "https://checkout.stripe.com/x"))
            item = create.call_args.kwargs["params"]["line_items"][0]["price_data"]
            self.assertEqual((item["currency"], item["unit_amount"], item["recurring"]["interval"]), ("usd", 149900, "month"))
            self.client.post("/intl/checkout/", {"plan": "trades", "currency": "gbp", "back": "/en/websites-for-plumbers-and-electricians/"})
            params = create.call_args.kwargs["params"]
            self.assertEqual((params["line_items"][0]["price_data"]["currency"], params["line_items"][0]["price_data"]["unit_amount"]), ("gbp", 59900))
            self.assertEqual(params["metadata"]["app"], "sterr-agency-plan")
            r = self.client.post("/intl/checkout/", {"plan": "spark", "currency": "gbp", "back": "/en/website-design-cost/"})
            self.assertEqual(r["Location"], "/en/website-design-cost/#contact")   # no pound price for Spark
            self.client.post("/intl/checkout/", {"plan": "spark", "currency": "usd", "back": "https://evil.example/"})
            self.assertTrue(create.call_args.kwargs["params"]["cancel_url"].startswith("https://sterragency.com/#"))   # never off-site

    def test_buttons_only_when_payments_are_on(self):
        with override_settings(GROWTH_PAYMENTS=True, STRIPE_SECRET_KEY="sk_test_x"):
            self.assertIn('name="plan" value="spark"', self.client.get("/").content.decode())
        with override_settings(GROWTH_PAYMENTS=False):
            self.assertNotIn('name="plan" value="spark"', self.client.get("/").content.decode())

    @override_settings(LEAD_NOTIFY_EMAILS=["owner@example.com"], EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_a_paid_plan_becomes_a_lead_and_tells_the_team(self):
        from apps.growth.views import _on_checkout
        _on_checkout({"id": "cs_1", "mode": "subscription", "payment_status": "paid", "subscription": "sub_x",
                      "metadata": {"app": "sterr-agency-plan", "plan": "trades", "currency": "gbp", "source_page": "/en/x/"},
                      "customer_details": {"name": "Sam", "email": "sam@example.com", "phone": "+447700900123", "address": {"country": "GB"}},
                      "custom_fields": [{"key": "business", "text": {"value": "EC Electrical"}}]})
        lead = IntlLead.objects.get()
        self.assertEqual((lead.company, lead.quoted_price, lead.country), ("EC Electrical", "£599", "GB"))
        self.assertIn("sub_x", lead.message)
        self.assertEqual(len(mail.outbox), 1)

    def test_ai_visibility_sits_right_above_the_plans(self):
        home = self.client.get("/").content.decode()
        self.assertLess(home.index('id="ai-visibility"'), home.index('id="pricing"'))
        tr = self.client.get("/web-sitesi-yaptirma/").content.decode()
        self.assertLess(tr.index('id="ai-visibility"'), tr.index('id="paketler"'))
        for html in (home, tr):
            self.assertIsNone(re.search(r"\bSEO\b", re.sub(r"<[^>]+>", " ", html)))
