import json
import re
from datetime import date, timedelta
from decimal import Decimal
from io import StringIO
from types import SimpleNamespace
from unittest import mock

import requests
import stripe
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.db import IntegrityError, connection, models
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import formats, timezone, translation

from apps.core import google
from apps.core.languages import LANGS
from apps.core.testing import closing
from apps.intl.content import company_page

from . import billing, last_day, linksterr
from . import evidence, notifications
from .content import CONTENT, CREATORS, PAGES, PLATFORMS, UI, alternates, followers_menu, page_path, routes, ui_for
from .forms import clean_handle, clean_video_url, valid_handle
from .models import AccountActivity, AgencySubscription, Customer, Dispute, StripeEvent, SubscriptionStat
from .constants import SITE_KEY, TERMS_VERSION, has_language, pages_for
from .plan import PLANS
from .validate import check, counted

WEBHOOK_SECRET = "whsec_test"
MAIL = dict(LEAD_NOTIFY_EMAILS=["owner@example.com"], GROWTH_NOTIFY_EMAILS=["ekinsipahi8@gmail.com"],
            EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
STRIPE_ON = dict(GROWTH_PAYMENTS=True, STRIPE_SECRET_KEY="sk_test_x", STRIPE_WEBHOOK_SECRET=WEBHOOK_SECRET, STRIPE_3DS="", **MAIL)
STRIPE_OFF = dict(GROWTH_PAYMENTS=False, STRIPE_SECRET_KEY="", **MAIL)
CODES = {lang.code for lang in LANGS}
PERIOD_END = int((timezone.now() + timedelta(days=30)).timestamp())


def stripe_sub(status="active", sub_id="sub_1", **extra):
    """A Stripe subscription as webhooks deliver it (period end on the items, as in newer API versions)."""
    return {"id": sub_id, "object": "subscription", "status": status, "customer": "cus_1", "cancel_at_period_end": False,
            "items": {"data": [{"current_period_end": PERIOD_END}]}, "metadata": {}, **extra}


class ContentTests(SimpleTestCase):
    def test_every_language_and_platform_is_complete(self):
        self.assertEqual(set(UI), CODES)
        self.assertEqual(PLATFORMS, ("instagram", "tiktok", "youtube"))
        for platform in PLATFORMS:
            self.assertEqual(set(CONTENT[platform]), {code for code in CODES if has_language(platform, code)}, platform)
        self.assertEqual(set(CONTENT["instagram"]), CODES)
        self.assertEqual(set(CONTENT["youtube"]), {"en"})   # YouTube is written in English only
        self.assertEqual(set(CREATORS), CODES)

    def test_every_language_passes_the_copy_check(self):
        for code in sorted(UI):
            with self.subTest(code=code):
                self.assertEqual(check(code), [])

    def test_titles_and_headlines_are_unique_across_the_whole_language(self):
        for code in UI:
            pages = [CONTENT[pl][code][page] for pl in PLATFORMS if code in CONTENT[pl] for page in pages_for(pl)]
            pages += [CREATORS[code][page] for page in CREATORS[code]["keywords"]]
            for field in ("title", "h1"):
                texts = [page[field] for page in pages]
                self.assertEqual(sorted({t for t in texts if texts.count(t) > 1}), [], (code, field))

    def test_influencer_packages(self):
        self.assertEqual([p["key"] for p in PLANS], ["starter", "rising", "pro"])
        self.assertEqual([str(p["price"]) for p in PLANS], ["79.99", "149.99", "279.99"])
        self.assertEqual([p["followers"] for p in PLANS], [(1000, 4000), (2000, 8000), (4000, 16000)])
        for p in PLANS:  # the followers are the only number: no plan carries one for likes or comments
            self.assertEqual(set(p) - {"popular"}, {"key", "price", "followers"})

    def test_alternates_and_routes(self):
        alts = dict(alternates("likes", "tiktok"))
        self.assertEqual(len(alts), len(CONTENT["tiktok"]) + 1)
        self.assertEqual(alts["x-default"], alts["en"])
        self.assertEqual(alts["en"], "/en/tiktok-likes-packages/")
        self.assertEqual(alternates("geo:uk"), [])
        paths = [r[0] for r in routes()]
        self.assertEqual(len(paths), len(set(paths)))

    def test_followers_menu_has_every_section_and_the_account(self):
        labels = [label for label, url in followers_menu("en")]
        self.assertEqual(labels, ["Instagram Followers", "Instagram Packages", "Instagram Likes", "Instagram Views", "Instagram Comments",
                                  "TikTok Followers", "TikTok Packages", "TikTok Likes", "TikTok Views", "TikTok Comments",
                                  "YouTube Subscribers", "YouTube Packages", "YouTube Likes", "YouTube Views", "YouTube Comments",
                                  "Instagram promotion", "TikTok promotion", "For creators", "My account"])
        # A language without YouTube pages links to the English hub instead.
        for code in ("tr", "de"):
            self.assertIn(("YouTube (EN)", "/en/youtube-subscribers/"), followers_menu(code))
            self.assertEqual(sum("youtube" in url for label, url in followers_menu(code)), 1)

    def test_youtube_has_its_own_pages_words_and_languages(self):
        self.assertEqual(len(pages_for("youtube")), 15)
        self.assertEqual(pages_for("tiktok"), PAGES)
        paths = {route for route, code, page, platform in routes() if platform == "youtube"}
        self.assertEqual(len(paths), 15)
        self.assertTrue(all(path.startswith("en/") for path in paths))
        self.assertIn("en/youtube-shorts-views/", paths)
        self.assertEqual(dict(alternates("views", "youtube")), {"en": "/en/youtube-views-packages/", "x-default": "/en/youtube-views-packages/"})
        # Subscribers and a channel on YouTube; followers everywhere else; other languages keep their own strings.
        you, insta = ui_for("en", "youtube"), ui_for("en", "instagram")
        self.assertEqual(you["plan_followers"], "{followers} subscribers / month")
        self.assertEqual(insta["plan_followers"], "{followers} followers / month")
        self.assertIn("channel", you["public_warning"])
        self.assertEqual(you["eyebrow"], "Real YouTube growth")   # not overridden: the shared string, filled
        self.assertEqual(ui_for("de", "youtube")["plan_followers"], ui_for("de", "instagram")["plan_followers"])
        self.assertNotIn("f_video", insta)

    def test_youtube_handles_and_video_links(self):
        for raw in ("@My-Channel", "https://www.youtube.com/@My-Channel/videos", "youtube.com/@My-Channel?si=abc", "m.youtube.com/@My-Channel"):
            self.assertEqual(clean_handle(raw), "My-Channel")
            self.assertTrue(valid_handle(clean_handle(raw), "youtube"))
        self.assertFalse(valid_handle(clean_handle("https://www.youtube.com/channel/UCabcdefghijk"), "youtube"))   # no @name
        self.assertFalse(valid_handle("ab", "youtube"))
        self.assertFalse(valid_handle("my-channel", "instagram"))   # "-" only exists in YouTube handles
        watch = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        for raw in (watch, "https://youtu.be/dQw4w9WgXcQ?si=x", "https://m.youtube.com/watch?feature=share&v=dQw4w9WgXcQ&t=3",
                    "youtube.com/live/dQw4w9WgXcQ"):
            self.assertEqual(clean_video_url(raw), watch)
        self.assertEqual(clean_video_url("youtube.com/shorts/dQw4w9WgXcQ"), "https://www.youtube.com/shorts/dQw4w9WgXcQ")
        self.assertEqual(clean_video_url(""), "")
        for raw in ("https://www.youtube.com/@brand", "https://vimeo.com/1", "not a link"):
            self.assertIsNone(clean_video_url(raw))

    def test_handle_cleaning(self):
        for raw in ("@Brand.Name", "brand.name", "https://www.instagram.com/brand.name/?igsh=abc", "instagram.com/brand.name",
                    "https://www.tiktok.com/@brand.name?lang=en", "tiktok.com/brand.name"):
            self.assertEqual(clean_handle(raw).lower(), "brand.name")

    def test_period_end_in_old_and_new_api_shapes(self):
        self.assertEqual(billing.period_end({"current_period_end": PERIOD_END}).timestamp(), PERIOD_END)
        self.assertEqual(billing.period_end(stripe_sub()).timestamp(), PERIOD_END)
        self.assertEqual(billing.invoice_subscription({"subscription": "sub_1"}), "sub_1")
        self.assertEqual(billing.invoice_subscription({"parent": {"subscription_details": {"subscription": "sub_2"}}}), "sub_2")


class PageTests(TestCase):
    def test_every_page_renders_with_packages_and_links_back_to_the_hub(self):
        for route, code, page, platform in routes():
            with self.subTest(route=route):
                r = self.client.get("/" + route)
                self.assertEqual(r.status_code, 200)
                html = r.content.decode()
                self.assertIn('name="plan"', html)
                self.assertNotRegex(html, r"\bSEO\b")
                if page != "main":
                    self.assertIn(f'href="{page_path(code, "main", platform)}"', html)

    def test_main_page_links_to_every_page(self):
        """Every page is open to Google again (2026-12-24), so the main page lists them all, in every language."""
        for platform in PLATFORMS:
            html = self.client.get(page_path("en", "main", platform)).content.decode()
            for page in pages_for(platform)[1:]:
                self.assertIn(f'href="{page_path("en", page, platform)}"', html, (platform, page))
        german = self.client.get(page_path("de", "main", "tiktok")).content.decode()
        for page in pages_for("tiktok")[1:]:
            self.assertIn(f'href="{page_path("de", page, "tiktok")}"', german)

    def test_with_the_closing_on_the_main_page_skips_the_merged_pages(self):
        """The rule of 2026-12-22: a page whose subject moved into a fuller one gets no link from a page Google gets
        (apps/core/google.py); the packs keep theirs for visitors from Bing and ChatGPT. A language out of Google
        lists all its pages."""
        with closing():
            for platform in PLATFORMS:
                html = self.client.get(page_path("en", "main", platform)).content.decode()
                for page in pages_for(platform)[1:]:
                    self.assertEqual(f'href="{page_path("en", page, platform)}"' in html, page not in google.MERGED["en", platform], (platform, page))
            german = self.client.get(page_path("de", "main", "tiktok")).content.decode()
            for page in pages_for("tiktok")[1:]:
                self.assertIn(f'href="{page_path("de", page, "tiktok")}"', german)

    def test_language_menu_leads_to_the_same_page_in_the_other_language(self):
        html = self.client.get(page_path("en", "pricing", "instagram")).content.decode()
        self.assertIn(f'href="{page_path("tr", "pricing", "instagram")}"', html)
        self.assertIn(f'href="{page_path("de", "pricing", "instagram")}"', html)
        with closing():     # the rule of 2026-12-22: Turkish prices are on the packages page
            html = self.client.get(page_path("en", "pricing", "instagram")).content.decode()
            self.assertIn(f'href="{page_path("tr", "packages", "instagram")}"', html)
            self.assertNotIn(f'href="{page_path("tr", "pricing", "instagram")}"', html)
            self.assertIn(f'href="{page_path("de", "pricing", "instagram")}"', html)

    def test_creators_hub_renders_and_links_both_platforms(self):
        from .content import CREATOR_PAGES, creator_path, creator_routes
        self.assertEqual(len(creator_routes()), len(CREATORS) * len(CREATOR_PAGES))
        html = self.client.get(creator_path("en", "main")).content.decode()
        for platform in PLATFORMS:
            self.assertIn(f'href="{page_path("en", "main", platform)}#start"', html)
            self.assertIn(f'href="{page_path("en", google.answered_by("en", "agency", platform), platform)}"', html)
        self.assertIn(f'href="{creator_path("en", "main")}"', self.client.get(page_path("en", "main")).content.decode())

    def test_creators_hub_is_public_in_turkish_and_english_only(self):
        """An agency page: the other languages redirect to English and leave the sitemap, the
        hreflang set and the menus; their follower pages stay and don't link to it."""
        from .content import CREATOR_PAGES, creator_path
        for page in CREATOR_PAGES:
            for code in ("de", "ar"):
                with self.subTest(code=code, page=page):
                    self.assertRedirects(self.client.get(creator_path(code, page)), creator_path("en", page),
                                         status_code=301, fetch_redirect_response=False)
        for code in ("en", "tr"):
            html = self.client.get(creator_path(code, "main")).content.decode()
            self.assertEqual(len(re.findall(r'<link rel="alternate" hreflang=', html)), 3)   # tr, en, x-default
            self.assertNotIn('hreflang="de"', html)
        body = self.client.get("/sitemaps/creators.xml").content.decode()
        self.assertEqual(body.count("<loc>"), 2 * len(CREATOR_PAGES))                # every page, in English and Turkish
        with closing():
            body = self.client.get("/sitemaps/creators.xml").content.decode()
            self.assertEqual(body.count("<loc>"), 2 * (len(CREATOR_PAGES) - len(google.CREATORS_MERGED)))
        self.assertNotIn(creator_path("de", "main"), body)
        german = self.client.get(page_path("de", "main")).content.decode()
        self.assertNotIn(f'href="{creator_path("de", "main")}"', german)
        self.assertNotIn(CREATORS["de"]["nav"], [label for label, url in followers_menu("de")])
        self.assertIn(CREATORS["tr"]["nav"], [label for label, url in followers_menu("tr")])
        with override_settings(AGENCY_LANGS=["en", "de"]):
            self.assertEqual(self.client.get(creator_path("de", "main")).status_code, 200)

    def test_sitemap_index_and_follower_sections(self):
        index = self.client.get("/sitemap.xml").content.decode()
        for section in ("instagram-followers", "tiktok-followers", "youtube-subscribers", "creators"):
            self.assertIn(f"/sitemaps/{section}.xml</loc>", index)
        youtube = self.client.get("/sitemaps/youtube-subscribers.xml").content.decode()
        self.assertEqual(youtube.count("<url>"), 15)
        self.assertEqual(len(re.findall(r"<loc>https?://[^/]+/en/", youtube)), 15)   # English only
        self.assertIn("/en/youtube-subscribers/</loc>", youtube)
        body = self.client.get("/sitemaps/tiktok-followers.xml").content.decode()
        # every page of every language again (2026-12-24), with the packs and the countries
        self.assertEqual(body.count("<url>"), sum(platform == "tiktok" for route, code, page, platform in routes()))
        for path in (page_path("tr", "pack_3k", "tiktok"), page_path("de", "views_reels", "tiktok"),
                     page_path("tr", "views_reels", "tiktok"), page_path("en", "views_reels", "tiktok")):
            self.assertIn(f"{path}</loc>", body)
        self.assertIn('hreflang="x-default"', body)
        self.assertIn('hreflang="de"', body)
        self.assertFalse(any("instagram" in loc for loc in re.findall(r"<loc>([^<]+)</loc>", body)))
        self.assertIn("Disallow: /account/", self.client.get("/robots.txt").content.decode())

    def test_with_the_closing_on_the_follower_sections_shrink(self):
        with closing():
            youtube = self.client.get("/sitemaps/youtube-subscribers.xml").content.decode()
            gone = len(google.MERGED["en", "youtube"]) + 2                               # merged pages and the two pack pages
            self.assertEqual(youtube.count("<url>"), 15 - gone)
            body = self.client.get("/sitemaps/tiktok-followers.xml").content.decode()
            # English and Turkish, without the pack pages and the pages that moved into a fuller one
            merged = sum(len(google.MERGED[code, "tiktok"]) for code in google.OPEN_LANGS)
            self.assertEqual(body.count("<url>"), 2 * (len(PAGES) - 5) - merged)    # five pack pages
            self.assertNotIn(page_path("tr", "pack_3k", "tiktok"), body)
            self.assertNotIn(page_path("de", "views_reels", "tiktok"), body)
            self.assertNotIn(page_path("tr", "views_reels", "tiktok"), body)       # answered on the views page
            self.assertIn(page_path("en", "views_reels", "tiktok"), body)

    def test_hero_shows_every_package_price(self):
        for page in ("guide_buy", "likes", "comments_custom"):
            html = self.client.get(page_path("de", page, "tiktok")).content.decode()
            for amount in ("$79.99", "$149.99", "$279.99"):
                self.assertIn(amount, html.split('id="start"')[0])

    def test_order_form_warns_in_red_that_the_account_must_be_public(self):
        for code, text in (("en", "Your account must be public, not private."),
                           ("tr", "Hesabınız gizli değil, herkese açık olmalı."), ("de", "Ihr Konto muss öffentlich sein, nicht privat.")):
            for platform in ("instagram", "tiktok"):
                html = self.client.get(page_path(code, "main", platform)).content.decode()
                form = html.split('id="start"')[1].split("</form>")[0]
                self.assertRegex(form, r'class="public-warning"[^>]*>.*' + re.escape(text))
        self.assertIn("public-warning", self.client.get(reverse("growth:success") + "?lang=en&platform=tiktok").content.decode())
        css = open("static/css/site.css", encoding="utf-8").read()
        self.assertRegex(css, r"\.public-warning \{[^}]*color: #ff6b6b")

    def test_order_form_shows_in_red_and_in_a_chart_where_followers_come_from(self):
        """Instagram and TikTok only, right under the location field; every language has it."""
        from apps.growth import audience
        for code in ("en", "tr", "es", "ar"):
            gu = ui_for(code, "instagram")
            for platform in ("instagram", "tiktok"):
                form = self.client.get(page_path(code, "main", platform)).content.decode().split('id="start"')[1].split("</form>")[0]
                block = form.split('name="location"')[1].split('name="phone"')[0]
                self.assertRegex(block, r'class="public-warning"[^>]*>.*' + re.escape(gu["country_notice"].replace("'", "&#x27;")))
                self.assertEqual(block.count('class="audience__slice"'), audience.SHOWN + 1)      # eight languages and "Other"
                self.assertEqual(block.count("<li data-i="), audience.SHOWN + 1)                    # the legend carries every number
                self.assertIn(gu["audience_langs"]["en"], block)
                self.assertIn(gu["audience_other"], block)
        en, tr = ui_for("en", "tiktok"), ui_for("tr", "tiktok")
        rows = audience.slices(en["audience_langs"], en["audience_other"], en["audience_pct"])
        self.assertEqual([r["label"] for r in rows[:3]], ["56%", "9%", "6%"])
        self.assertEqual(sum(int(r["label"].rstrip("%")) for r in rows), 100)                       # whole percents add up
        self.assertAlmostEqual(sum(r["share"] for r in rows), 100, places=1)
        self.assertEqual(len({r["color"] for r in rows}), len(rows))
        self.assertEqual(audience.slices(tr["audience_langs"], tr["audience_other"], tr["audience_pct"])[0]["label"], "%56")
        self.assertEqual(audience.biggest_hidden(en["audience_langs"]), "2%")
        # A language without a name counts under "Other"; the rest keep their colours.
        fewer = {k: v for k, v in en["audience_langs"].items() if k in ("en", "es")}
        self.assertEqual([r["label"] for r in audience.slices(fewer, "Other")], ["56%", "9%", "35%"])
        youtube = self.client.get("/en/youtube-subscribers/").content.decode().split('id="start"')[1].split("</form>")[0]
        self.assertNotIn("data-audience", youtube)

    def test_chart_takes_its_numbers_from_linksterr_and_no_page_waits_for_them(self):
        from django.core.cache import cache
        from apps.growth import audience
        forget = lambda: (cache.delete(audience.KEPT), cache.delete(audience.KEPT + "-asking"))
        forget()
        self.addCleanup(forget)
        self.assertEqual(audience.shares(), audience.SNAPSHOT)                     # no token: the snapshot, nothing asked
        report = {"languages": [{"code": "en", "name": "English", "pct": 40.0}, {"code": "pt-BR", "name": "Portuguese", "pct": 20.0},
                                {"code": "pt", "name": "Portuguese", "pct": 5.0}, {"code": "es", "name": "Spanish", "pct": 10.0},
                                {"code": "other", "name": "Other", "pct": 25.0}]}
        with mock.patch("apps.growth.audience.linksterr.audience", return_value=report):
            self.assertEqual(audience.refresh(), (("en", 40.0), ("pt", 25.0), ("es", 10.0)))   # pt-BR is Portuguese, "other" is no language
        form = self.client.get(page_path("en", "main", "instagram")).content.decode().split('id="start"')[1].split("</form>")[0]
        self.assertRegex(form, r"<span>English</span><b>40%</b>.*<span>Portuguese</span><b>25%</b>.*<span>Spanish</span><b>10%</b>.*<span>Other languages</span><b>25%</b>")
        # An answer that can't be read, or that is no real mix, changes nothing: the last good numbers stay.
        for bad in (None, {"languages": [{"code": "en", "name": "English", "pct": 3.0}]}, {"languages": []}):
            with mock.patch("apps.growth.audience.linksterr.audience", return_value=bad):
                self.assertIsNone(audience.refresh())
        self.assertEqual(audience.shares()[0], ("en", 40.0))
        # Nothing kept yet and a token: the page gets the snapshot at once, one request goes out behind it.
        forget()
        with override_settings(LINKSTERR_AGENCY_TOKEN="agency-test-token"), mock.patch("apps.growth.audience.threading.Thread") as thread:
            self.assertEqual(audience.shares(), audience.SNAPSHOT)
            audience.shares()
        self.assertEqual(thread.call_count, 1)
        thread.assert_called_with(target=audience.refresh, daemon=True)

    def test_order_form_keeps_the_chosen_package_in_sight(self):
        """The form names the chosen package, a price chip jumps straight to the form, and a page
        that comes back with errors can be taken to the first one."""
        html = self.client.get(page_path("en", "main", "instagram")).content.decode()
        self.assertEqual(html.split('class="price-strip')[1].split("</div>")[0].count('href="#order" data-pick='), 3)
        card = html.split('id="order"')[1].split("</form>")[0]
        self.assertRegex(card, r'class="order-pick">.*Your package.*<b data-order-name>Rising Influencer</b>.*\$149\.99.*href="#plans">Change</a>')
        self.assertIn('<fieldset class="plans" id="plans">', html)
        bad = self.client.post(reverse("growth:order"), {"lang": "en", "page": "main", "platform": "instagram", "plan": "pro"}).content.decode()
        self.assertIn("data-form-errors=", bad)
        self.assertRegex(bad, r"<b data-order-name>Pro Influencer</b>")
        js = open("static/js/site.js", encoding="utf-8").read()
        self.assertIn('gField.scrollIntoView({ block: "center" })', js)
        self.assertRegex(open("static/css/site.css", encoding="utf-8").read(), r"scroll-padding-top: \d+px")

    def test_youtube_pages_speak_of_subscribers_and_take_a_video(self):
        html = self.client.get("/en/youtube-subscribers/").content.decode()
        form = html.split('id="start"')[1].split("</form>")[0]
        self.assertIn('name="platform" value="youtube"', form)
        self.assertIn("new subscribers", form)
        self.assertNotIn("new followers", form)
        self.assertIn('name="video_url"', form)
        self.assertIn("YouTube channel handle", form)
        self.assertRegex(form, r'class="public-warning"[^>]*>.*Your channel and its videos must be public')
        self.assertIn('"serviceType":"Real YouTube subscribers"', html)
        self.assertEqual(len(re.findall(r'<link rel="alternate" hreflang=', html)), 2)   # en + x-default
        self.assertIn("Instant subscribers vs ", html)                                # the comparison table's own words
        insta = self.client.get("/en/instagram-followers/").content.decode()
        self.assertNotIn('name="video_url"', insta)
        self.assertIn('"serviceType":"Real Instagram followers"', insta)
        self.assertIn('href="/en/youtube-subscribers/"', insta)                       # in the menu and the hub cards
        self.assertIn('href="/en/youtube-subscribers/"', self.client.get("/").content.decode())   # Turkish menu: the English hub
        guide = self.client.get("/en/youtube-subscribers/youtube-monetization-requirements/").content.decode()
        self.assertIn('"@type":"Article"', guide)
        self.assertIn("We don't promise monetization", guide.replace("&#x27;", "'"))

    def test_pages_preselect_a_package(self):
        self.assertRegex(self.client.get(page_path("en", "pack_10k")).content.decode(), r'value="pro"[^>]*checked')
        self.assertRegex(self.client.get(page_path("en", "pack_1k")).content.decode(), r'value="starter"[^>]*checked')
        self.assertRegex(self.client.get(page_path("en", "likes")).content.decode(), r'value="rising"[^>]*checked')

    def test_service_pages_have_their_own_paths(self):
        self.assertEqual(page_path("en", "likes_monthly"), "/en/monthly-instagram-likes/")
        self.assertEqual(page_path("tr", "views_reels"), "/" + CONTENT["instagram"]["tr"]["subs"]["views_reels"].lstrip("/"))
        self.assertEqual(self.client.get("/en/instagram-reels-views/").status_code, 200)


class FreshCache:
    """The IP rate limit lives in the cache; every test starts with a clean one."""

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        super().setUp()


def order_data(**extra):
    data = {"lang": "en", "page": "main", "platform": "instagram", "plan": "rising", "handle": "@My.Brand",
            "location": "Berlin, Germany", "phone": "+49 (151) 234-56789", "email": "Buyer@Example.com",
            "password": "s3cret-pass", "consent": "on"}
    data.update(extra)
    return data


@override_settings(**STRIPE_OFF)
class RequestModeTests(FreshCache, TestCase):
    def test_order_creates_account_and_request(self):
        r = self.client.post(reverse("growth:order"), order_data())
        sub = AgencySubscription.objects.get()
        self.assertRedirects(r, f"{reverse('growth:success')}?lang=en&platform=instagram&sub={sub.pk}", fetch_redirect_response=False)
        self.assertEqual((sub.status, sub.handle, sub.plan, str(sub.amount)), ("requested", "my.brand", "rising", "149.99"))
        user = get_user_model().objects.get(username="buyer@example.com")
        self.assertEqual(sub.user, user)
        self.assertTrue(Customer.objects.filter(user=user, lang="en").exists())
        self.assertTrue(sub.notified)
        subjects = [m.subject for m in mail.outbox]
        self.assertIn("We received your request: Rising Influencer for @my.brand on Instagram", subjects)
        self.assertEqual(sub.phone, "+4915123456789")
        team = next(m for m in mail.outbox if "başvurusu" in m.subject)
        self.assertIn("Telefon: +4915123456789  (https://wa.me/4915123456789)", team.body)
        page = self.client.get(r["Location"]).content.decode()
        self.assertIn("lead-event", page)
        self.assertIn("signup-event", page)
        self.assertIn("Rising Influencer", page)

    def test_youtube_order_takes_a_channel_handle_and_a_video(self):
        data = order_data(platform="youtube", handle="https://www.youtube.com/@My-Channel/videos",
                          video_url="https://youtu.be/dQw4w9WgXcQ?si=abc")
        r = self.client.post(reverse("growth:order"), data)
        sub = AgencySubscription.objects.get()
        self.assertRedirects(r, f"{reverse('growth:success')}?lang=en&platform=youtube&sub={sub.pk}", fetch_redirect_response=False)
        self.assertEqual((sub.platform, sub.handle, sub.video_url), ("youtube", "my-channel", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"))
        self.assertIn("We received your request: Rising Influencer for @my-channel on YouTube", [m.subject for m in mail.outbox])
        team = next(m for m in mail.outbox if "başvurusu" in m.subject)
        self.assertIn("YouTube: @my-channel  (https://www.youtube.com/@my-channel)", team.body)
        page = self.client.get(r["Location"]).content.decode()
        self.assertIn("Your request for the Rising Influencer package for @my-channel is in", page)
        self.assertIn("Your channel and its videos must be public", page)

    def test_youtube_order_needs_an_at_handle_and_a_real_video_link(self):
        bad_channel = order_data(platform="youtube", handle="https://www.youtube.com/channel/UCabcdefghijklmnop")
        self.assertContains(self.client.post(reverse("growth:order"), bad_channel), "Enter your channel&#x27;s @handle", status_code=400)
        bad_video = order_data(platform="youtube", handle="@my-channel", video_url="https://vimeo.com/1")
        self.assertContains(self.client.post(reverse("growth:order"), bad_video), "Paste a link to a YouTube video", status_code=400)
        self.assertFalse(AgencySubscription.objects.exists())
        # The video is optional, and other platforms never store one.
        self.client.post(reverse("growth:order"), order_data(platform="youtube", handle="@my-channel"))
        self.assertEqual(AgencySubscription.objects.get().video_url, "")
        self.client.post(reverse("growth:order"), order_data(password="s3cret-pass", video_url="https://youtu.be/dQw4w9WgXcQ"))
        self.assertEqual(AgencySubscription.objects.get(platform="instagram").video_url, "")
        self.assertEqual(self.client.post(reverse("growth:order"), order_data(password="s3cret-pass", handle="my-brand")).status_code, 400)

    def test_phone_is_required_and_checked(self):
        for phone in ("", "12-34", "call me"):
            r = self.client.post(reverse("growth:order"), order_data(phone=phone))
            self.assertEqual(r.status_code, 400)
        self.assertFalse(AgencySubscription.objects.exists())
        self.assertContains(self.client.post(reverse("growth:order"), order_data(phone="12")), "Enter a valid phone number", status_code=400)
        self.client.post(reverse("growth:order"), order_data(phone="0090 532 123 45 67"))
        self.assertEqual(AgencySubscription.objects.get().phone, "+905321234567")

    def test_existing_email_needs_the_right_password(self):
        get_user_model().objects.create_user("buyer@example.com", "buyer@example.com", "the-real-one")
        r = self.client.post(reverse("growth:order"), order_data())
        self.assertEqual(r.status_code, 400)
        self.assertFalse(AgencySubscription.objects.exists())
        r = self.client.post(reverse("growth:order"), order_data(password="the-real-one", platform="tiktok", plan="starter"))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(AgencySubscription.objects.get().platform, "tiktok")

    def test_signed_in_order_needs_no_email_or_password(self):
        user = get_user_model().objects.create_user("me@example.com", "me@example.com", "pass-word-1")
        self.client.force_login(user)
        data = order_data()
        del data["email"], data["password"]
        self.assertEqual(self.client.post(reverse("growth:order"), data).status_code, 302)
        self.assertEqual(AgencySubscription.objects.get().email, "me@example.com")

    def test_invalid_plan_and_short_password(self):
        r = self.client.post(reverse("growth:order"), order_data(plan="mega", password="short"))
        self.assertEqual(r.status_code, 400)
        self.assertFalse(get_user_model().objects.exists())

    def test_honeypot(self):
        self.client.post(reverse("growth:order"), order_data(fax="bot"))
        self.assertFalse(AgencySubscription.objects.exists())


@override_settings(**STRIPE_ON)
class CheckoutTests(FreshCache, TestCase):
    session = SimpleNamespace(id="cs_test_1", url="https://checkout.stripe.com/c/pay/cs_test_1")

    def signed_in(self):
        user = get_user_model().objects.create_user("me@example.com", "me@example.com", "pass-word-1")
        Customer.objects.create(user=user, email_verified=True)
        self.client.force_login(user)
        return user

    def test_unverified_email_gets_a_link_that_goes_straight_to_payment(self):
        r = self.client.post(reverse("growth:order"), order_data(plan="pro"))
        self.assertEqual(r["Location"], f"{reverse('growth:account')}?lang=en&verify=sent")
        sub = AgencySubscription.objects.get()
        self.assertEqual((sub.status, sub.plan), ("pending", "pro"))
        link = re.search(r"https?://[^/\s]+(/account/verify/\S+/)", mail.outbox[-1].body).group(1)
        self.client.logout()
        with mock.patch("apps.growth.billing.create_checkout", return_value=self.session) as create:
            r = self.client.get(link)
        self.assertEqual((r.status_code, r["Location"]), (303, self.session.url))
        self.assertEqual(create.call_args.args[0].pk, sub.pk)
        self.assertTrue(Customer.objects.get().email_verified)
        sub.refresh_from_db()
        self.assertEqual(sub.stripe_checkout_session_id, "cs_test_1")
        self.assertIsNotNone(sub.terms_accepted_at)
        self.assertEqual(sub.terms_version, TERMS_VERSION)
        self.assertIn("cancel", create.call_args.kwargs["note"])

    def test_verified_customer_goes_straight_to_stripe_and_retries_reuse_the_unpaid_one(self):
        self.signed_in()
        data = order_data(platform="tiktok", plan="starter")
        del data["email"], data["password"]
        with mock.patch("apps.growth.billing.create_checkout", return_value=self.session) as create:
            r = self.client.post(reverse("growth:order"), data)
            self.client.post(reverse("growth:order"), {**data, "plan": "pro", "location": "Paris"})
        self.assertEqual((r.status_code, r["Location"]), (303, self.session.url))
        sub = AgencySubscription.objects.get()
        self.assertEqual((sub.platform, sub.plan, str(sub.amount), sub.location), ("tiktok", "pro", "279.99", "Paris"))
        self.assertEqual(create.call_count, 2)
        self.assertFalse([m for m in mail.outbox if "owner@example.com" in m.to])  # unpaid: no team email

    def test_stripe_down_shows_the_form_again(self):
        self.signed_in()
        data = order_data()
        del data["email"], data["password"]
        with mock.patch("apps.growth.billing.create_checkout", side_effect=stripe.APIConnectionError("down")):
            r = self.client.post(reverse("growth:order"), data)
        self.assertEqual(r.status_code, 502)

    def test_success_page_activates_once(self):
        user = self.signed_in()
        sub = AgencySubscription.objects.create(user=user, email=user.email, handle="brand", location="Rome", plan="starter",
                                                amount="79.99", stripe_checkout_session_id="cs_ok")
        session = SimpleNamespace(id="cs_ok", status="complete", payment_status="paid", subscription="sub_1")
        url = f"{reverse('growth:success')}?lang=en&platform=instagram&sub={sub.pk}&session_id=cs_ok"
        with mock.patch("apps.growth.billing.retrieve_checkout", return_value=session), \
             mock.patch("apps.growth.billing.retrieve_subscription", return_value=stripe_sub()):
            first = self.client.get(url).content.decode()
            second = self.client.get(url).content.decode()
        self.assertIn("purchase-event", first)
        self.assertNotIn("purchase-event", second)
        sub.refresh_from_db()
        self.assertEqual((sub.status, sub.stripe_subscription_id, sub.stripe_customer_id), ("active", "sub_1", "cus_1"))
        self.assertEqual(int(sub.current_period_end.timestamp()), PERIOD_END)
        subjects = [m.subject for m in mail.outbox]
        self.assertEqual(subjects.count("Your campaign has started: Starter Creator for @brand on Instagram"), 1)
        self.assertEqual(sum("(ödendi)" in s for s in subjects), 1)

    def test_success_page_confirms_an_earlier_paid_session(self):
        user = self.signed_in()
        sub = AgencySubscription.objects.create(user=user, email=user.email, handle="brand", location="Rome", plan="starter",
                                                amount="79.99", stripe_checkout_session_id="cs_second")
        data = {"id": "cs_first", "status": "complete", "payment_status": "paid", "subscription": "sub_1",
                "client_reference_id": str(sub.pk),
                "metadata": {"subscription_id": str(sub.pk), "platform": "instagram", "handle": "brand", "plan": "starter"},
                "success_url": f"{settings.SITE_URL}{reverse('growth:success')}?lang=en&platform=instagram&sub={sub.pk}"}
        session = SimpleNamespace(**{k: data[k] for k in ("id", "status", "payment_status", "subscription")},
                                  to_dict=lambda: data)
        url = f"{reverse('growth:success')}?lang=en&platform=instagram&sub={sub.pk}&session_id=cs_first"
        with mock.patch("apps.growth.billing.retrieve_checkout", return_value=session), \
             mock.patch("apps.growth.billing.retrieve_subscription", return_value=stripe_sub()):
            self.assertIn("purchase-event", self.client.get(url).content.decode())
        sub.refresh_from_db()
        self.assertEqual(sub.status, "active")

    def test_billing_portal(self):
        user = self.signed_in()
        AgencySubscription.objects.create(user=user, email=user.email, handle="brand", location="Rome", amount="79.99",
                                          status="active", stripe_customer_id="cus_1")
        with mock.patch("apps.growth.billing.portal_url", return_value="https://billing.stripe.com/p/x") as portal:
            r = self.client.post(reverse("growth:billing"), {"lang": "en"})
        self.assertEqual((r.status_code, r["Location"]), (303, "https://billing.stripe.com/p/x"))
        self.assertEqual(portal.call_args.args[0], "cus_1")
        self.assertContains(self.client.get(reverse("growth:account") + "?lang=en"), "Manage billing or cancel")


@override_settings(**STRIPE_ON)
class StripePriceTests(TestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.sub = AgencySubscription.objects.create(email="a@example.com", handle="brand", location="Rome", platform="tiktok",
                                                     plan="pro", amount="279.99")

    def checkout_params(self, prices):
        client = mock.Mock()
        client.v1.prices.list.return_value = SimpleNamespace(data=prices)
        client.v1.checkout.sessions.create.return_value = SimpleNamespace(id="cs", url="u")
        with mock.patch("apps.growth.billing._client", return_value=client):
            billing.create_checkout(self.sub, "https://s/ok", "https://s/cancel")
        self.assertEqual(client.v1.prices.list.call_args.kwargs["params"]["lookup_keys"], ["sterr_tiktok_pro_monthly_usd"])
        return client.v1.checkout.sessions.create.call_args.kwargs["params"]

    def test_uses_the_monthly_price_from_setup_stripe(self):
        params = self.checkout_params([SimpleNamespace(id="price_pro", unit_amount=27999)])
        self.assertEqual(params["payment_method_options"], {"card": {"request_three_d_secure": "any"}})
        self.assertEqual(params["mode"], "subscription")
        self.assertEqual(params["line_items"], [{"quantity": 1, "price": "price_pro"}])
        self.assertEqual(params["subscription_data"]["metadata"]["subscription_id"], str(self.sub.pk))

    def test_portal_configuration_from_real_stripe_objects(self):
        confs = [stripe.StripeObject.construct_from({"id": "bpc_other", "metadata": {}}, "sk"),
                 stripe.StripeObject.construct_from({"id": "bpc_ours", "metadata": {"app": billing.PORTAL_TAG}}, "sk")]
        client = mock.Mock()
        client.v1.billing_portal.configurations.list.return_value = SimpleNamespace(data=confs)
        with mock.patch("apps.growth.billing._client", return_value=client):
            self.assertEqual(billing.portal_configuration(), "bpc_ours")

    def test_retrieve_subscription_with_decimal_fields(self):
        # A real Stripe subscription: price.unit_amount_decimal comes back as a Decimal.
        sub = stripe.Subscription.construct_from({"id": "sub_1", "object": "subscription", "status": "active", "items": {
            "object": "list", "data": [{"object": "subscription_item", "current_period_end": 1700000000,
                                        "price": {"object": "price", "id": "p", "unit_amount_decimal": "7999"}}]}}, "sk")
        client = mock.Mock()
        client.v1.subscriptions.retrieve.return_value = sub
        with mock.patch("apps.growth.billing._client", return_value=client):
            data = billing.retrieve_subscription("sub_1")
        self.assertEqual(data["items"]["data"][0]["price"]["unit_amount_decimal"], "7999")
        self.assertIsNotNone(billing.period_end(data))

    def test_falls_back_to_inline_monthly_price_when_missing_or_outdated(self):
        params = self.checkout_params([SimpleNamespace(id="price_old", unit_amount=9900)])
        data = params["line_items"][0]["price_data"]
        self.assertEqual((data["unit_amount"], data["recurring"]), (27999, {"interval": "month"}))


def signed(payload):
    body = json.dumps(payload)
    return body, stripe.WebhookSignature.generate_signature_header(body, WEBHOOK_SECRET)


@override_settings(**STRIPE_ON)
class WebhookTests(TestCase):
    def setUp(self):
        self.sub = AgencySubscription.objects.create(email="a@example.com", handle="brand", location="Berlin", lang="de",
                                                     plan="rising", amount="149.99", stripe_checkout_session_id="cs_1")

    def send(self, event_id, event_type, obj, stripe_obj=None):
        body, header = signed({"id": event_id, "type": event_type, "data": {"object": obj}})
        at_stripe = stripe_obj or (obj if obj.get("object") == "subscription" else stripe_sub())
        with mock.patch("apps.growth.billing.retrieve_subscription", return_value=at_stripe):
            return self.client.post(reverse("growth:webhook"), body, content_type="application/json", HTTP_STRIPE_SIGNATURE=header)

    def checkout(self, event_id="evt_1", **extra):
        obj = {"id": "cs_1", "mode": "subscription", "payment_status": "paid", "client_reference_id": str(self.sub.pk),
               "subscription": "sub_1", **extra}
        return self.send(event_id, "checkout.session.completed", obj)

    def team(self, words):
        return [m for m in mail.outbox if words in m.subject]

    def test_bad_signature_rejected(self):
        r = self.client.post(reverse("growth:webhook"), "{}", content_type="application/json", HTTP_STRIPE_SIGNATURE="t=1,v1=nope")
        self.assertEqual(r.status_code, 400)

    def test_paid_checkout_activates_and_emails_once(self):
        self.assertEqual(self.checkout().status_code, 200)
        self.assertEqual(self.checkout().content, b"duplicate")
        self.send("evt_2", "invoice.paid", {"id": "in_1", "subscription": "sub_1", "billing_reason": "subscription_create"})
        self.sub.refresh_from_db()
        self.assertEqual((self.sub.status, self.sub.stripe_subscription_id), ("active", "sub_1"))
        self.assertIsNotNone(self.sub.started_at)
        self.assertEqual(sum(m.subject.startswith("Your campaign has started: Rising Influencer") for m in mail.outbox), 1)
        team = self.team("paketi (ödendi)")
        self.assertEqual(len(team), 1)
        self.assertEqual(team[0].to, ["owner@example.com", "ekinsipahi8@gmail.com"])
        self.assertIn("Rising Influencer", team[0].body)
        self.assertEqual(StripeEvent.objects.count(), 2)

    def test_an_error_while_handling_is_never_taken_for_a_repeat(self):
        broken = mock.Mock(side_effect=IntegrityError("a column we did not fill in"))
        with mock.patch.dict("apps.growth.views.HANDLERS", {"invoice.paid": broken}), self.assertRaises(IntegrityError):
            self.send("evt_9", "invoice.paid", {"id": "in_9"})            # a 500: Stripe sends it again
        self.assertFalse(StripeEvent.objects.exists())

    def test_welcome_email_speaks_of_subscribers_on_youtube(self):
        self.checkout()
        insta = next(m for m in mail.outbox if m.subject.startswith("Your campaign has started"))
        self.assertIn("a typical month brings 2,000-8,000 new followers. Likes and comments come along with them, usually in "
                      "similar numbers.", insta.body)
        self.assertEqual(counted("en", insta.body), [])   # no number of likes or comments
        self.assertIn("keep your account public while the package runs", insta.body)
        self.assertIn("we show your profile to real people every day and ask them to follow you, like your latest post", insta.body)
        self.assertNotIn("watch", insta.body)  # Instagram visitors are not asked to watch anything
        self.assertNotIn("{", insta.body)
        mail.outbox.clear()
        AgencySubscription.objects.filter(pk=self.sub.pk).update(platform="youtube", handle="my-channel", status="pending",
                                                                 started_at=None, stripe_subscription_id="")
        self.send("evt_y", "checkout.session.completed", {"id": "cs_1", "mode": "subscription", "payment_status": "paid",
                                                          "client_reference_id": str(self.sub.pk), "subscription": "sub_1"})
        you = next(m for m in mail.outbox if m.subject.startswith("Your campaign has started"))
        self.assertIn("for @my-channel on YouTube", you.subject)
        self.assertIn("we show your channel to real people every day and ask them to subscribe, watch your latest video, like it", you.body)
        self.assertIn("2,000-8,000 new subscribers. Likes and comments come along with them, usually in similar numbers.", you.body)
        self.assertEqual(counted("en", you.body), [])
        self.assertIn("instant subscribers are bots", you.body)
        self.assertIn("keep your channel public while the package runs", you.body)
        self.assertNotIn("follower", you.body)
        self.assertNotIn("{", you.body)
        self.assertIn("YouTube influencer paketi (ödendi)", self.team("paketi (ödendi)")[0].subject)

    def test_start_mail_says_what_visitors_are_asked(self):
        # TikTok visitors watch the latest video, YouTube visitors the video the customer named, if there is one.
        self.sub.refresh_from_db()
        for platform, video, asked in (
                ("tiktok", "", "follow you, watch your latest video, like it and leave a comment. Each of them decides."),
                ("youtube", "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "subscribe, watch the video you named, like it and leave a comment.")):
            mail.outbox.clear()
            self.sub.platform, self.sub.video_url = platform, video
            notifications.confirm_payment(self.sub)
            self.assertIn(f"every day and ask them to {asked}", mail.outbox[0].body)
            self.assertNotIn("{", mail.outbox[0].body)

    def test_another_sites_checkout_is_skipped(self):
        # Other sites share the Stripe account: a numeric reference that happens to match our id is not ours.
        r = self.checkout(id="cs_other_site", client_reference_id=str(self.sub.pk), metadata={"subscription_id": str(self.sub.pk)})
        self.assertEqual(r.status_code, 200)
        self.send("evt_9", "customer.subscription.updated", stripe_sub(sub_id="sub_other", metadata={"subscription_id": str(self.sub.pk)}))
        self.sub.refresh_from_db()
        self.assertEqual((self.sub.status, self.sub.stripe_subscription_id), ("pending", ""))
        self.assertFalse(mail.outbox)

    def earlier_session(self, **extra):
        meta = {"subscription_id": str(self.sub.pk), "platform": "instagram", "handle": "brand", "plan": "rising"}
        return {"id": "cs_0", "mode": "subscription", "payment_status": "paid", "client_reference_id": str(self.sub.pk),
                "subscription": "sub_1", "metadata": meta,
                "success_url": f"{settings.SITE_URL}{reverse('growth:success')}?lang=de&platform=instagram&sub={self.sub.pk}"
                               "&session_id={CHECKOUT_SESSION_ID}", **extra}

    def test_paying_the_first_of_two_opened_checkouts_activates(self):
        # 6 Dec 2026, #12: checkout opened twice, the first session paid; the stored id was the second one.
        self.send("evt_inv", "invoice.paid", {"id": "in_1", "subscription": "sub_1", "billing_reason": "subscription_create"})
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.status, "pending")             # the invoice alone does not know the package yet
        self.send("evt_c0", "checkout.session.completed", self.earlier_session())
        self.sub.refresh_from_db()
        self.assertEqual((self.sub.status, self.sub.stripe_subscription_id), ("active", "sub_1"))
        self.assertEqual(len(self.team("paketi (ödendi)")), 1)

    def test_an_earlier_session_must_be_ours_in_every_detail(self):
        growsterr = "https://growsterr.com/growth/success/?sub=%s" % self.sub.pk
        for i, extra in enumerate(({"success_url": growsterr}, {"client_reference_id": "999"},
                                   {"metadata": {"subscription_id": str(self.sub.pk), "platform": "instagram",
                                                 "handle": "someone_else", "plan": "rising"}})):
            self.send(f"evt_x{i}", "checkout.session.completed", self.earlier_session(**extra))
        self.sub.refresh_from_db()
        self.assertEqual((self.sub.status, self.sub.stripe_subscription_id), ("pending", ""))
        self.assertFalse(mail.outbox)

    def test_a_second_paid_session_does_not_rebind_an_active_package(self):
        self.checkout()
        self.send("evt_c2", "checkout.session.completed", self.earlier_session(id="cs_9", subscription="sub_2"),
                  stripe_obj=stripe_sub(sub_id="sub_2"))
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.stripe_subscription_id, "sub_1")

    def test_failed_payment_and_its_recovery_are_told_and_linksterr_is_asked_at_once(self):
        with mock.patch("apps.growth.linksterr.ping_soon") as ping:
            with self.captureOnCommitCallbacks(execute=True):
                self.checkout()
            self.assertEqual(ping.call_count, 1)  # first payment: Linksterr opens the campaign now
            with self.captureOnCommitCallbacks(execute=True):
                self.send("evt_f", "invoice.payment_failed", {"id": "in_f", "subscription": "sub_1"}, stripe_sub("past_due"))
            with self.captureOnCommitCallbacks(execute=True):
                self.send("evt_r", "invoice.paid", {"id": "in_r", "subscription": "sub_1", "billing_reason": "subscription_cycle"})
            self.assertEqual(ping.call_count, 3)
            with self.captureOnCommitCallbacks(execute=True):
                self.send("evt_same", "customer.subscription.updated", stripe_sub())
            self.assertEqual(ping.call_count, 3)  # nothing changed: no ping
        self.assertEqual(len(self.team("ödemesi alınamadı")), 1)
        self.assertEqual(len(self.team("ödemesi alındı")), 1)
        self.assertEqual(sum(m.subject == "Payment received: your campaign is running again" for m in mail.outbox), 1)

    def test_an_old_event_that_arrives_late_does_not_take_a_cancel_back(self):
        self.checkout()
        self.send("evt_c", "customer.subscription.updated", stripe_sub(cancel_at_period_end=True))
        self.send("evt_old", "customer.subscription.updated", stripe_sub(), stripe_sub(cancel_at_period_end=True))
        self.sub.refresh_from_db()
        self.assertTrue(self.sub.cancel_at_period_end)
        self.assertFalse(self.team("iptali geri alındı"))

    def test_another_sites_subscription_is_not_asked_for(self):
        body, header = signed({"id": "evt_x", "type": "customer.subscription.updated", "data": {"object": stripe_sub(sub_id="sub_other")}})
        with mock.patch("apps.growth.billing.retrieve_subscription") as retrieve:
            r = self.client.post(reverse("growth:webhook"), body, content_type="application/json", HTTP_STRIPE_SIGNATURE=header)
        self.assertEqual(r.status_code, 200)
        retrieve.assert_not_called()

    def test_unpaid_checkout_does_nothing(self):
        self.checkout(payment_status="unpaid")
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.status, "pending")
        self.assertFalse(mail.outbox)

    def test_renewal_failed_payment_cancel(self):
        self.checkout()
        renewal = {"id": "in_2", "parent": {"subscription_details": {"subscription": "sub_1"}},
                   "billing_reason": "subscription_cycle", "amount_paid": 14999}
        self.send("evt_3", "invoice.paid", renewal)
        self.assertEqual(len(self.team("yenilendi (ödendi)")), 1)
        self.send("evt_4", "invoice.payment_failed", {"id": "in_3", "subscription": "sub_1"}, stripe_sub("past_due"))
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.status, "past_due")
        self.send("evt_5", "customer.subscription.updated", stripe_sub(cancel_at_period_end=True))
        self.sub.refresh_from_db()
        self.assertEqual((self.sub.status, self.sub.cancel_at_period_end), ("active", True))
        self.send("evt_6", "customer.subscription.deleted", stripe_sub("canceled"))
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.status, "canceled")
        self.assertIsNotNone(self.sub.canceled_at)
        self.assertEqual(len(self.team("iptal edildi")), 1)
        self.assertEqual(sum(m.subject.startswith("Your campaign has started") for m in mail.outbox), 1)  # the welcome went out once
        self.assertEqual(len(self.team("ödemesi alınamadı")), 1)  # past_due: the campaign pauses
        self.assertEqual(sum(m.subject.startswith("We couldn't take your payment") for m in mail.outbox), 1)


@override_settings(**STRIPE_ON)
class CancelTests(TestCase):
    """Cancel from the dashboard or the reminder's link, take it back, the 3-day reminder."""

    def setUp(self):
        self.user = get_user_model().objects.create_user("me@example.com", "me@example.com", "pass-word-1")
        self.sub = AgencySubscription.objects.create(
            user=self.user, email="me@example.com", handle="brand", location="Berlin", lang="en", plan="starter",
            amount="79.99", status="active", started_at=timezone.now(), stripe_subscription_id="sub_1",
            stripe_customer_id="cus_1", current_period_end=timezone.now().replace(microsecond=0) + timedelta(days=2))
        self.url = reverse("growth:cancel", args=[self.sub.pk])
        self.at_stripe = {}   # what Stripe has and we do not know yet
        patcher = mock.patch("apps.growth.billing.retrieve_subscription", side_effect=self.stripe_has)
        self.retrieve = patcher.start()
        self.addCleanup(patcher.stop)

    def stripe_has(self, sub_id):
        sub = AgencySubscription.objects.get(stripe_subscription_id=sub_id)
        return stripe_sub(sub_id=sub_id, **{"items": {"data": [{"current_period_end": int(sub.current_period_end.timestamp())}]},
                                            **self.at_stripe})

    def event(self, event_id, **at_stripe):
        """Stripe has the subscription like this now and tells us."""
        self.at_stripe = at_stripe
        body, header = signed({"id": event_id, "type": "customer.subscription.updated", "data": {"object": self.stripe_has("sub_1")}})
        self.client.post(reverse("growth:webhook"), body, content_type="application/json", HTTP_STRIPE_SIGNATURE=header)
        self.sub.refresh_from_db()

    def cancel(self, path, data):
        with mock.patch("apps.growth.billing.set_cancel", return_value=stripe_sub(cancel_at_period_end=True)) as set_cancel:
            r = self.client.post(path, data)
        set_cancel.assert_called_once_with("sub_1", True)
        self.sub.refresh_from_db()
        return r

    def team(self, words):
        return [m for m in mail.outbox if words in m.subject]

    def test_cancel_from_the_dashboard(self):
        self.client.force_login(self.user)
        r = self.client.get(reverse("growth:account") + "?lang=en")
        self.assertContains(r, self.url)
        self.assertContains(self.client.get(self.url + "?lang=en"), "Yes, cancel")
        r = self.cancel(self.url, {"lang": "en"})
        self.assertContains(r, "Your subscription is canceled")
        self.assertEqual((self.sub.cancel_at_period_end, self.sub.cancel_source, self.sub.status), (True, "account", "active"))
        self.assertIsNotNone(self.sub.cancel_requested_at)
        team = self.team("iptal talebi")
        self.assertEqual(len(team), 1)
        self.assertIn("hesap panelinden", team[0].body)
        self.assertEqual(len([m for m in mail.outbox if m.subject.startswith("Cancellation confirmed")]), 1)
        # Stripe's own webhook for the same change sends nothing more.
        self.event("evt_c", cancel_at_period_end=True)
        self.assertEqual(len(self.team("iptal talebi")), 1)
        self.assertContains(self.client.get(reverse("growth:account") + "?lang=en"), reverse("growth:resume", args=[self.sub.pk]))

    def test_cancel_in_stripes_portal(self):
        """The portal writes cancel_at and leaves cancel_at_period_end False (flexible billing)."""
        self.client.force_login(self.user)
        end = int(self.sub.current_period_end.timestamp())
        account = reverse("growth:account") + "?lang=en"
        self.event("evt_p1", cancel_at=end)
        self.assertEqual((self.sub.cancel_at_period_end, self.sub.cancel_source, self.sub.status), (True, "stripe", "active"))
        self.assertEqual(len([m for m in mail.outbox if m.subject.startswith("Cancellation confirmed")]), 1)
        self.assertEqual(len(self.team("iptal talebi")), 1)
        self.assertContains(self.client.get(account), "Ends on")
        self.assertContains(self.client.get(account), reverse("growth:resume", args=[self.sub.pk]))
        self.event("evt_p2", cancel_at=None)                 # taken back in the portal
        self.assertFalse(self.sub.cancel_at_period_end)
        days_ago = timezone.now().replace(microsecond=0) - timedelta(days=3)
        self.event("evt_p_late", cancel_at=end, canceled_at=int(days_ago.timestamp()))
        self.assertEqual(self.sub.cancel_requested_at, days_ago)      # we hear of it late: the date is Stripe's
        self.event("evt_p_back", cancel_at=None)
        self.event("evt_p3", cancel_at=end + 40 * 86400)     # ends later: this month still renews
        self.assertFalse(self.sub.cancel_at_period_end)
        self.assertContains(self.client.get(account), "Renews on")

    def test_taking_back_a_cancel_clears_the_field_that_holds_it(self):
        client = mock.Mock()
        client.v1.subscriptions.update.return_value.to_dict.return_value = stripe_sub()
        for at_stripe, params in (({"cancel_at": PERIOD_END}, {"cancel_at": ""}),
                                  ({"cancel_at": PERIOD_END, "cancel_at_period_end": True}, {"cancel_at_period_end": False})):
            self.at_stripe = at_stripe
            with mock.patch("apps.growth.billing._client", return_value=client):
                billing.set_cancel("sub_1", False)
            client.v1.subscriptions.update.assert_called_with("sub_1", params=params)
        with mock.patch("apps.growth.billing._client", return_value=client):
            billing.set_cancel("sub_1", True)
        client.v1.subscriptions.update.assert_called_with("sub_1", params={"cancel_at_period_end": True})

    def test_cancel_stays_possible_while_new_orders_are_closed(self):
        self.client.force_login(self.user)
        with override_settings(GROWTH_PAYMENTS=False):
            page = self.client.get(reverse("growth:account") + "?lang=en")
            self.assertContains(page, self.url)
            self.assertContains(page, reverse("growth:billing"))
            self.assertContains(self.client.get(self.url + "?lang=en"), "Yes, cancel")
            self.cancel(self.url, {"lang": "en"})
        self.assertTrue(self.sub.cancel_at_period_end)

    def test_cancel_needs_the_owner(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)  # signed out: to the login page
        other = get_user_model().objects.create_user("x@example.com", "x@example.com", "pass-word-1")
        self.client.force_login(other)
        self.assertContains(self.client.get(self.url + "?lang=en"), "This link no longer works")

    def test_reminder_once_per_period(self):
        body, header = signed({"id": "evt_u", "type": "invoice.upcoming", "data": {"object": {
            "parent": {"subscription_details": {"subscription": "sub_1"}}, "amount_due": 7999}}})
        for _ in range(2):
            self.client.post(reverse("growth:webhook"), body, content_type="application/json", HTTP_STRIPE_SIGNATURE=header)
        call_command("send_renewal_reminders", stdout=StringIO())
        reminders = [m for m in mail.outbox if m.subject.startswith("Your Starter Creator package renews in 2 days")]
        self.assertEqual(len(reminders), 1)
        text = reminders[0].body
        self.assertNotIn("cancel", text.split("--")[0].lower())  # only the small note at the very end mentions it
        self.assertIn("manage or cancel your subscription any time in your account", text.split("--")[1])
        self.assertIn("/account/?lang=en", text)

    def test_reminder_command_skips_far_or_canceling(self):
        far = AgencySubscription.objects.create(email="f@example.com", handle="far", location="x", plan="rising", amount="149.99",
                                                status="active", stripe_subscription_id="sub_2",
                                                current_period_end=timezone.now() + timedelta(days=20))
        AgencySubscription.objects.filter(pk=self.sub.pk).update(cancel_at_period_end=True)
        call_command("send_renewal_reminders", stdout=StringIO())
        self.assertFalse(mail.outbox)
        far.refresh_from_db()
        self.assertIsNone(far.reminded_for)

    # --- the last day: "renews tomorrow" --------------------------------------------------------

    def renews_in(self, **delta):
        end = timezone.now().replace(microsecond=0) + timedelta(**delta)   # Stripe counts in seconds
        AgencySubscription.objects.filter(pk=self.sub.pk).update(current_period_end=end)
        self.sub.refresh_from_db()
        return end

    def last_day_mails(self):
        return [m for m in mail.outbox if "less than 24 hours from now" in m.body]

    def test_last_day_email_once_per_period(self):
        noon = timezone.now().replace(hour=12, minute=0, second=0, microsecond=0)
        with mock.patch("django.utils.timezone.now", return_value=noon):
            end = self.renews_in(hours=23, minutes=50)
            AgencySubscription.objects.filter(pk=self.sub.pk).update(reminded_for=end)   # the 3-day reminder has gone out
            self.assertEqual((last_day.run(), last_day.run()), (1, 0))
        sent = self.last_day_mails()
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0].to, ["me@example.com"])
        with translation.override("en"):
            english_day = formats.date_format(end, "F j, Y")
        self.assertEqual(sent[0].subject, "Your Starter Creator package renews tomorrow")
        # The card is charged at an hour, and for half the world that is another day: the hour and UTC stand with the date.
        for words in ("$79.99", "@brand on Instagram", "If you'd like to cancel, sign in to your account here", "/account/?lang=en",
                      f"renews tomorrow: on {english_day} at {end:%H:%M} UTC, less than 24 hours from now"):
            self.assertIn(words, sent[0].body)
        self.assertEqual(sent[0].extra_headers, {"Idempotency-Key": f"last-day-{self.sub.pk}-{end:%Y%m%d%H%M}"})
        self.assertNotIn("{", sent[0].subject + sent[0].body)
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.last_day_for, end)
        with mock.patch("django.utils.timezone.now", return_value=noon + timedelta(days=30)):   # the next month gets its own
            AgencySubscription.objects.filter(pk=self.sub.pk).update(current_period_end=end + timedelta(days=30))
            self.assertEqual(last_day.run(), 1)

    def test_last_day_email_that_goes_out_late_counts_the_hours(self):
        for left, words in (({"hours": 23, "minutes": 50}, "tomorrow"), ({"hours": 5, "minutes": 10}, "in 5 hours"),
                            ({"hours": 1, "minutes": 10}, "in an hour"), ({"minutes": 20}, "within the hour")):
            mail.outbox.clear()
            self.renews_in(**left)
            self.assertEqual(last_day.run(), 1)
            self.assertEqual(mail.outbox[0].subject, f"Your Starter Creator package renews {words}")

    def test_no_reminder_on_top_of_the_last_day_email(self):
        self.renews_in(hours=23)
        call_command("send_renewal_reminders", stdout=StringIO())
        self.assertEqual([m.subject for m in mail.outbox], ["Your Starter Creator package renews tomorrow"])

    def test_last_day_email_only_for_packages_that_renew(self):
        self.renews_in(hours=30)
        self.assertEqual(last_day.run(), 0)                       # not the last day yet
        self.renews_in(hours=-1)
        self.assertEqual(last_day.run(), 0)                       # over
        self.renews_in(hours=20)
        for change in ({"cancel_at_period_end": True}, {"status": "past_due"}, {"status": "canceled"}, {"stripe_subscription_id": ""}):
            keep = {k: getattr(self.sub, k) for k in change}
            AgencySubscription.objects.filter(pk=self.sub.pk).update(**change)
            self.assertEqual(last_day.run(), 0, change)
            AgencySubscription.objects.filter(pk=self.sub.pk).update(**keep)
        self.assertFalse(self.last_day_mails())

    def test_last_day_email_canceled_a_moment_ago_is_not_sent(self):
        self.renews_in(hours=20)
        listed = last_day.due().get()
        AgencySubscription.objects.filter(pk=self.sub.pk).update(cancel_at_period_end=True)
        self.assertFalse(last_day.send(listed))
        self.assertFalse(mail.outbox)

    def test_last_day_email_asks_stripe_first(self):
        end = self.renews_in(hours=20)
        self.at_stripe = {"cancel_at": int(end.timestamp())}                       # canceled there, no message reached us
        self.assertEqual(last_day.run(), 0)
        self.assertFalse(self.last_day_mails())
        self.sub.refresh_from_db()
        self.assertEqual((self.sub.cancel_at_period_end, self.sub.last_day_for), (True, None))
        self.assertEqual(len([m for m in mail.outbox if m.subject.startswith("Cancellation confirmed")]), 1)
        self.assertEqual((last_day.run(), self.retrieve.call_count), (0, 1))       # it is no longer on the list

    def test_last_day_email_when_stripe_has_another_period(self):
        end = self.renews_in(hours=20)
        self.at_stripe = {"items": {"data": [{"current_period_end": int((end + timedelta(days=30)).timestamp())}]}}
        self.assertEqual((last_day.run(), last_day.run()), (0, 0))                 # already renewed: nothing is due tomorrow
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.current_period_end, end + timedelta(days=30))
        self.assertFalse(mail.outbox)

    def test_last_day_email_waits_while_stripe_does_not_answer(self):
        self.renews_in(hours=20)
        self.retrieve.side_effect = OSError("no answer")
        with self.assertLogs("apps.growth.last_day", "ERROR"):
            self.assertEqual(last_day.run(), 0)
        self.assertFalse(mail.outbox)
        self.retrieve.side_effect = self.stripe_has
        self.assertEqual(last_day.run(), 1)

    def test_last_day_email_that_failed_is_tried_again(self):
        self.renews_in(hours=20)
        with mock.patch("apps.growth.notifications.EmailMessage.send", side_effect=OSError("mail server down")):
            self.assertEqual(last_day.run(), 0)
        self.sub.refresh_from_db()
        self.assertIsNone(self.sub.last_day_for)
        self.assertEqual(self.sub.mail_error, "Son gün e-postası: mail server down")       # the team sees it in the admin
        self.assertEqual(last_day.run(), 1)
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.mail_error, "")

    def test_last_day_email_names_the_price_stripe_will_take(self):
        ends = {"current_period_end": int(self.renews_in(hours=20).timestamp())}
        self.event("evt_price", items={"data": [{**ends, "price": {"unit_amount": 14999, "currency": "usd"}}]})   # changed there by hand
        self.assertEqual(str(self.sub.amount), "149.99")
        self.event("evt_other", items={"data": [{**ends, "price": {"unit_amount": 500000, "currency": "try"}}]})   # we only sell in dollars
        self.assertEqual(str(self.sub.amount), "149.99")
        self.assertEqual(last_day.run(), 1)
        self.assertIn("$149.99 will then be charged", self.last_day_mails()[0].body)
        AgencySubscription.objects.filter(pk=self.sub.pk).update(amount="79.99", last_day_for=None)      # the news never reached us
        self.at_stripe["items"] = {"data": [{**ends, "price": {"unit_amount": 14999, "currency": "usd"}}]}
        self.assertEqual((last_day.run(), last_day.run()), (0, 1))                                        # taken over, then sent
        self.assertIn("$149.99 will then be charged", self.last_day_mails()[-1].body)

    def test_a_cancel_we_hear_of_only_after_the_end_is_on_record(self):
        end = int(self.sub.current_period_end.timestamp())
        days_ago = timezone.now().replace(microsecond=0) - timedelta(days=9)
        self.event("evt_ended", status="canceled", cancel_at=end, canceled_at=int(days_ago.timestamp()))
        self.assertEqual((self.sub.status, self.sub.cancel_requested_at, self.sub.cancel_source), ("canceled", days_ago, "stripe"))
        self.assertNotIn("never canceled", str(evidence.build(self.sub)))

    @override_settings(EMAIL_BACKEND="apps.leads.resend_backend.ResendEmailBackend", RESEND_API_KEY="re_test")
    def test_last_day_email_goes_once_even_if_the_mail_services_answer_is_lost(self):
        self.renews_in(hours=20)
        with mock.patch("apps.leads.resend_backend.requests.post", side_effect=TimeoutError("no answer")) as post:
            self.assertEqual(last_day.run(), 0)                                    # taken or not? we cannot know
        name = post.call_args.kwargs["headers"]["Idempotency-Key"]
        with mock.patch("apps.leads.resend_backend.requests.post", return_value=mock.Mock(status_code=409, text="used")) as post:
            self.assertEqual((last_day.run(), last_day.run()), (1, 0))             # "I have one of this name": it is sent
        self.assertEqual(post.call_args.kwargs["headers"]["Idempotency-Key"], name)
        with mock.patch("apps.leads.resend_backend.requests.post", return_value=mock.Mock(status_code=409, text="other")):
            with self.assertRaises(RuntimeError):                                  # an email without a name: an error stays an error
                mail.EmailMessage("s", "b", "a@example.com", ["b@example.com"]).send()

    def test_the_health_check_is_the_sites_own_clock(self):
        with mock.patch("apps.core.health.last_day.run_soon") as run_soon:
            self.assertEqual(self.client.get("/healthz").content, b"ok")
            run_soon.assert_called_once_with()
            run_soon.side_effect = RuntimeError("no thread left")
            with self.assertLogs("apps.core.health", "ERROR"):
                self.assertEqual(self.client.get("/healthz").content, b"ok")

    @override_settings(LINKSTERR_AGENCY_TOKEN="agency-test-token", GROWTH_API_TOKEN="tok_test")
    def test_linksterrs_visit_starts_the_check(self):
        url = reverse("growth:api_subscriptions")
        with mock.patch("apps.growth.last_day.cache.add", side_effect=[True, False]), mock.patch("apps.growth.last_day.threading.Thread") as thread:
            self.client.get(url, HTTP_AUTHORIZATION="Bearer nobody")
            self.client.get(url, HTTP_AUTHORIZATION="Bearer tok_test")
            thread.assert_not_called()
            for _ in range(2):                                    # the second visit within 10 minutes starts nothing
                self.assertEqual(self.client.get(url, HTTP_AUTHORIZATION="Bearer agency-test-token").status_code, 200)
        thread.assert_called_once_with(target=last_day._background, daemon=True)
        thread.return_value.start.assert_called_once()

    def test_resume(self):
        AgencySubscription.objects.filter(pk=self.sub.pk).update(cancel_at_period_end=True, cancel_source="account",
                                                                 cancel_requested_at=timezone.now())
        self.client.force_login(self.user)
        with mock.patch("apps.growth.billing.set_cancel", return_value=stripe_sub()) as set_cancel:
            r = self.client.post(reverse("growth:resume", args=[self.sub.pk]), {"lang": "en"})
        set_cancel.assert_called_once_with("sub_1", False)
        self.assertEqual(r["Location"], f"{reverse('growth:account')}?lang=en&resumed=1")
        self.sub.refresh_from_db()
        self.assertEqual((self.sub.cancel_at_period_end, self.sub.cancel_source, self.sub.cancel_requested_at), (False, "", None))
        self.assertEqual(len(self.team("iptali geri alındı")), 1)


@override_settings(**STRIPE_ON)
class DisputeTests(FreshCache, TestCase):
    def setUp(self):
        super().setUp()
        self.user = get_user_model().objects.create_user("me@example.com", "me@example.com", "pass-word-1")
        self.sub = AgencySubscription.objects.create(
            user=self.user, email="me@example.com", handle="brand", location="Berlin", plan="rising", amount="149.99",
            status="active", started_at=timezone.now() - timedelta(days=12), stripe_subscription_id="sub_1",
            stripe_customer_id="cus_1", current_period_end=timezone.now() + timedelta(days=18), ip="203.0.113.9",
            terms_accepted_at=timezone.now() - timedelta(days=12), terms_version=TERMS_VERSION)
        SubscriptionStat.objects.create(subscription=self.sub, date=timezone.now().date(), new_followers=140, impressions=1200,
                                        visits=310, confirms=95, countries={"DE": {"impressions": 900, "visits": 200, "confirms": 70}})

    def dispute(self, event_id, status="needs_response", traced=("sub_1", "cus_1")):
        obj = {"id": "dp_1", "object": "dispute", "amount": 14999, "reason": "product_not_received", "status": status,
               "charge": "ch_1", "payment_intent": "pi_1", "evidence_details": {"due_by": 1767225600}}
        body, header = signed({"id": event_id, "type": f"charge.dispute.{'created' if status == 'needs_response' else 'closed'}",
                               "data": {"object": obj}})
        with mock.patch("apps.growth.billing.dispute_subscription", return_value=traced), \
                mock.patch("apps.growth.billing.stage_evidence") as stage:
            self.client.post(reverse("growth:webhook"), body, content_type="application/json", HTTP_STRIPE_SIGNATURE=header)
        return stage

    def test_dispute_stages_evidence_and_tells_the_team(self):
        self.client.force_login(self.user)  # a sign-in and a dashboard visit are on record
        self.client.get(reverse("growth:account") + "?lang=en")
        stage = self.dispute("evt_d1")
        dispute_id, evidence = stage.call_args.args
        self.assertEqual(dispute_id, "dp_1")
        self.assertIn("@brand", evidence["product_description"])
        self.assertIn("203.0.113.9", evidence["cancellation_policy_disclosure"])
        self.assertIn("follow step shown 1,200 times", evidence["uncategorized_text"])
        self.assertIn("DE 900", evidence["uncategorized_text"])
        self.assertIn("opened the growth dashboard", evidence["access_activity_log"])
        self.assertIn("never canceled", evidence["cancellation_rebuttal"])
        self.assertTrue(all(len(v) <= 20000 for v in evidence.values()))
        d = Dispute.objects.get()
        self.assertEqual((d.subscription_id, str(d.amount), d.evidence_staged), (self.sub.pk, "149.99", True))
        team = [m for m in mail.outbox if "itiraz (dispute) açıldı" in m.subject]
        self.assertEqual(len(team), 1)
        self.assertIn("dashboard.stripe.com/disputes/dp_1", team[0].body)
        self.dispute("evt_d2", status="won")
        self.assertEqual(Dispute.objects.get().status, "won")
        self.assertIn("KAZANILDI", [m for m in mail.outbox if "itirazı sonuçlandı" in m.subject][0].body)

    def test_youtube_evidence_speaks_of_subscribers_and_the_channel(self):
        AgencySubscription.objects.filter(pk=self.sub.pk).update(platform="youtube", handle="my-channel")
        self.sub.refresh_from_db()
        text = " ".join(evidence.build(self.sub).values())
        for part in ("YouTube account @my-channel (https://www.youtube.com/@my-channel)", "customer's public channel",
                     "real visitors of our own network of websites and ask them to subscribe, watch, like and comment; each person decides whether to do so (typically 2,000-8,000 new subscribers a month",
                     "subscribe step shown 1,200 times", "310 visited the channel", "140 new subscribers (estimated)",
                     "for example 1,000 subscribers", "Outstanding subscriber balance"):
            self.assertIn(part, text)
        for word in ("follower", "follow step", "follow rate", "the profile"):
            self.assertNotIn(word, text)
        self.assertNotIn("{", text)

    def test_unreconciled_shortfall_is_not_claimed_as_delivered(self):
        from .evidence import build

        self.sub.refresh_from_db()
        result = build(self.sub)
        self.assertIn("not yet reconciled", result["uncategorized_text"])
        self.assertIn("not a zero balance", result["uncategorized_text"])
        self.assertIn("do not assert full delivery", result["refund_refusal_explanation"])
        self.assertIn("no new subscription or payment is required", result["cancellation_rebuttal"])

    def test_canceled_subscription_keeps_reconciled_shortfall_in_stripe_evidence(self):
        self.sub.reconciled_target = 2000
        self.sub.reconciled_delivered = 1450
        self.sub.reconciled_at = timezone.now()
        self.sub.reconciliation_note = "Two paid periods, invoice records checked; verified delivery export."
        self.sub.cancel_requested_at = timezone.now()
        self.sub.cancel_source = "stripe"
        self.sub.save()
        from .views import sync
        sync(stripe_sub("canceled"))
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.status, "canceled")
        self.assertEqual(self.sub.outstanding_followers, 550)
        stage = self.dispute("evt_carryover")
        result = stage.call_args.args[1]
        self.assertIn("outstanding follower balance 550", result["uncategorized_text"])
        self.assertIn("Cancellation does not clear", result["cancellation_rebuttal"])
        self.assertIn("verified delivery allocated to those targets 1,450", result["uncategorized_text"])
        self.assertNotIn("was delivered every day", result["refund_refusal_explanation"])

    def test_balance_floors_at_zero_and_partial_reconciliation_is_rejected(self):
        from django.core.exceptions import ValidationError

        self.sub.reconciled_target = 1000
        with self.assertRaises(ValidationError):
            self.sub.clean()
        self.sub.reconciled_delivered = 1200
        self.sub.reconciled_at = timezone.now()
        with self.assertRaises(ValidationError):
            self.sub.clean()
        self.sub.reconciliation_note = "Paid period and verified delivery checked."
        self.sub.clean()
        self.assertEqual(self.sub.outstanding_followers, 0)

    def test_terms_explain_carryover_after_cancellation(self):
        response = self.client.get(reverse("core:terms"))
        self.assertContains(response, "Devreden büyüme ve iptal sonrası tamamlama")
        self.assertContains(response, "you do not need to subscribe again or make another payment")
        # The date on the page is the version customers accept (TERMS_VERSION); 2a says what visitors are asked.
        with translation.override("tr"):
            shown = formats.date_format(date.fromisoformat(TERMS_VERSION), "j F Y")
        self.assertContains(response, f"Son güncelleme: {shown}")
        self.assertContains(response, "Bunu yapıp yapmamaya her ziyaretçi kendisi karar verir.")

    def test_another_sites_dispute_is_skipped(self):
        stage = self.dispute("evt_d3", traced=("sub_x", "cus_x"))
        stage.assert_not_called()
        self.assertFalse(Dispute.objects.exists())
        self.assertFalse(mail.outbox)

    def test_evidence_page_in_admin(self):
        admin = get_user_model().objects.create_superuser("boss", "boss@example.com", "pass-word-1")
        self.client.force_login(admin)
        r = self.client.get(reverse("admin:growth_agencysubscription_evidence", args=[self.sub.pk]))
        self.assertContains(r, "service record for @brand")
        self.assertContains(r, "follow step shown 1,200 times")
        self.assertFalse(AccountActivity.objects.filter(user=admin).exists())  # staff sign-ins aren't customer activity

    def test_the_evidence_page_is_for_staff_who_may_see_packages(self):
        self.client.force_login(get_user_model().objects.create_user("writer", "writer@example.com", "pass-word-1", is_staff=True))
        self.assertEqual(self.client.get(reverse("admin:growth_agencysubscription_evidence", args=[self.sub.pk])).status_code, 403)

    def test_while_stripe_does_not_answer_a_dispute_is_not_lost(self):
        """Tracing the payment behind it fails: Stripe has to send the dispute again."""
        def failing(error):
            def ask(params):
                raise error
            return SimpleNamespace(v1=SimpleNamespace(invoice_payments=SimpleNamespace(list=ask)))

        dispute = {"id": "dp_1", "payment_intent": "pi_1"}
        with mock.patch("apps.growth.billing._client", return_value=failing(stripe.APIConnectionError("no answer"))):
            self.assertRaises(stripe.APIConnectionError, billing.dispute_subscription, dispute)
        with mock.patch("apps.growth.billing._client", return_value=failing(stripe.InvalidRequestError("no such payment", "payment"))):
            self.assertEqual(billing.dispute_subscription(dispute), ("", ""))

    def test_activity_log_once_an_hour(self):
        self.client.post(reverse("growth:login") + "?lang=en", {"email": "me@example.com", "password": "pass-word-1"})
        for _ in range(3):
            self.client.get(reverse("growth:account") + "?lang=en")
        self.assertEqual(sorted(AccountActivity.objects.values_list("kind", flat=True)), ["dashboard", "login"])


@override_settings(GROWTH_API_TOKEN="tok_test", **MAIL)
class StatsApiTests(TestCase):
    def setUp(self):
        self.sub = AgencySubscription.objects.create(email="a@example.com", handle="brand", location="Oslo", amount="79.99",
                                                     status="active", started_at=timezone.now() - timedelta(days=5),
                                                     current_period_end=timezone.now() + timedelta(days=25))

    def post(self, payload, token="tok_test"):
        return self.client.post(reverse("growth:api_stats"), json.dumps(payload), content_type="application/json",
                                HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_token_required(self):
        self.assertEqual(self.post({"subscription_id": self.sub.pk}, token="nope").status_code, 401)
        self.assertEqual(self.client.get(reverse("growth:api_subscriptions")).status_code, 401)

    def test_lists_active_subscriptions(self):
        r = self.client.get(reverse("growth:api_subscriptions"), HTTP_AUTHORIZATION="Bearer tok_test")
        self.assertEqual([s["handle"] for s in r.json()["subscriptions"]], ["brand"])

    @override_settings(LINKSTERR_AGENCY_TOKEN="agency-test-token")
    @mock.patch("apps.growth.last_day.run_soon", new=mock.Mock())    # its thread would open a second database connection
    def test_linksterr_token_reads_subscriptions_but_cannot_write(self):
        AgencySubscription.objects.filter(pk=self.sub.pk).update(cancel_at_period_end=True, plan="pro", amount="279.99")
        r = self.client.get(reverse("growth:api_subscriptions") + "?status=active,past_due,canceled",
                            HTTP_AUTHORIZATION="Bearer agency-test-token")
        item = r.json()["subscriptions"][0]
        self.assertEqual((item["plan"], item["amount"], item["cancel_at_period_end"], item["canceled_at"]), ("pro", 279.99, True, None))
        self.assertIsNotNone(item["current_period_end"])
        self.assertEqual(self.post({"subscription_id": self.sub.pk, "new_followers": 5}, token="agency-test-token").status_code, 401)
        self.assertFalse(SubscriptionStat.objects.exists())
        self.assertEqual(item["video_url"], "")   # only YouTube packages carry a video
        video = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        AgencySubscription.objects.filter(pk=self.sub.pk).update(platform="youtube", handle="my-channel", video_url=video)
        r = self.client.get(reverse("growth:api_subscriptions") + "?status=active", HTTP_AUTHORIZATION="Bearer agency-test-token")
        item = r.json()["subscriptions"][0]
        self.assertEqual((item["platform"], item["handle"], item["video_url"]), ("youtube", "my-channel", video))

    def test_daily_stats(self):
        today = timezone.now().date()
        r = self.post({"updates": [
            {"subscription_id": self.sub.pk, "date": str(today - timedelta(days=2)), "followers": 1200, "likes": 40, "comments": 2},
            {"subscription_id": self.sub.pk, "date": str(today), "followers": 1650, "likes": 300, "comments": 9},
            {"subscription_id": 999999, "likes": 1},
            {"subscription_id": self.sub.pk, "likes": -1},
        ]})
        self.assertEqual(r.status_code, 207)
        self.sub.refresh_from_db()
        self.assertEqual((self.sub.start_followers, self.sub.current_followers, self.sub.gained), (1200, 1650, 450))
        self.post({"subscription_id": self.sub.pk, "date": str(today), "followers": 1700, "likes": 310, "comments": 9})
        self.assertEqual(SubscriptionStat.objects.count(), 2)
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.gained, 500)

    def test_delivery_evidence(self):
        r = self.post({"subscription_id": self.sub.pk, "date": "2026-11-04", "new_followers": 120, "impressions": 1500,
                       "visits": 300, "confirms": 110, "countries": {"no": {"impressions": 1500, "visits": 300, "confirms": 110}}})
        self.assertEqual(r.status_code, 200)
        stat = SubscriptionStat.objects.get()
        self.assertEqual((stat.impressions, stat.visits, stat.confirms), (1500, 300, 110))
        self.assertEqual(stat.countries, {"NO": {"impressions": 1500, "visits": 300, "confirms": 110}})
        r = self.post({"subscription_id": self.sub.pk, "countries": {"Norway": {"impressions": 1}}})
        self.assertEqual(r.status_code, 207)

    def test_our_count_of_new_followers_wins_over_the_follower_count(self):
        today = timezone.now().date()
        self.post({"updates": [
            {"subscription_id": self.sub.pk, "date": str(today - timedelta(days=1)), "followers": 1000, "new_followers": 80},
            {"subscription_id": self.sub.pk, "date": str(today), "followers": 1050, "new_followers": 120},
            {"subscription_id": self.sub.pk, "date": str(today - timedelta(days=2)), "new_followers": 40},
        ]})
        self.sub.refresh_from_db()
        daily = self.sub.daily()
        self.assertEqual([d["followers"] for d in daily], [40, 80, 120])
        self.assertEqual([(d["likes"], d["comments"]) for d in daily], [(None, None)] * 3)  # nothing invented
        self.assertEqual(self.sub.gained, 240)

    def test_dashboard_shows_the_numbers(self):
        user = get_user_model().objects.create_user("a@example.com", "a@example.com", "pass-word-1")
        self.sub.user = user
        self.sub.save()
        today = timezone.now().date()
        self.post({"updates": [{"subscription_id": self.sub.pk, "date": str(today - timedelta(days=3)), "followers": 4200, "likes": 500},
                               {"subscription_id": self.sub.pk, "date": str(today), "followers": 5400, "likes": 1500, "comments": 120}]})
        self.client.force_login(user)
        html = self.client.get(reverse("growth:account") + "?lang=en").content.decode()
        self.assertIn("Today", html)
        self.assertIn("+1,200", html)  # new followers today (count went 4,200 -> 5,400)
        for word in ("Likes", "Comments"):  # never shown: Linksterr does not measure them
            self.assertNotIn(f"<span>{word}</span>", html)
        self.assertIn("<rect", html)  # new followers per day
        self.assertIn("Day by day", html)
        self.assertIn("Renews on", html)
        # The red rule at the bottom of a running package: the account must be public.
        self.assertRegex(html, r'class="public-warning"[^>]*>.*Your account must be public, not private')
        self.sub.status, self.sub.canceled_at = "canceled", timezone.now()
        self.sub.save()
        self.assertNotIn("public-warning", self.client.get(reverse("growth:account") + "?lang=en").content.decode())


def linksterr_account(account="instagram:brand", days=(), readings=(), projection=None):
    return {"account": account, "platform": account.split(":")[0], "handle": account.split(":")[1],
            "projection": projection,
            "campaigns": [{"id": 2, "status": "active", "live": True, "period_start": None, "period_end": None,
                           "rate": 0.057, "own_weight": 0.1}] if days else [],
            "readings": list(readings), "days": list(days)}


def linksterr_day(date, new=40, visits=420, impressions=700, confirms=380, countries=None):
    return {"date": str(date), "live": True, "new_followers": new, "visits": visits, "impressions": impressions,
            "confirms": confirms, "countries": countries if countries is not None else {"DE": {"impressions": 500, "visits": 300, "confirms": 250}}}


@override_settings(LINKSTERR_AGENCY_TOKEN="agency-test-token", LINKSTERR_API_URL="https://linksterr.example", **MAIL)
class LinksterrTests(FreshCache, TestCase):
    def setUp(self):
        super().setUp()
        self.user = get_user_model().objects.create_user("me@example.com", "me@example.com", "pass-word-1")
        self.today = timezone.now().date()
        self.sub = AgencySubscription.objects.create(
            user=self.user, email="me@example.com", handle="Brand", location="Berlin", plan="starter", amount="79.99",
            status="active", started_at=timezone.now() - timedelta(days=5), stripe_subscription_id="sub_1",
            current_period_end=timezone.now() + timedelta(days=25))

    def respond(self, *accounts, status=200):
        response = mock.Mock(status_code=status)
        response.json.return_value = {"day": "UTC", "accounts": list(accounts)}
        response.raise_for_status.side_effect = None if status == 200 else requests.HTTPError(str(status))
        return mock.patch("apps.growth.linksterr.requests.get", return_value=response)

    def test_sync_stores_the_days_of_the_package(self):
        start = self.today - timedelta(days=5)
        days = [linksterr_day(start - timedelta(days=1), new=999),  # before the package: not ours
                linksterr_day(start, new=30, countries={"DE": {"impressions": 1, "visits": 2, "confirms": 3}, "": {"visits": 9}}),
                linksterr_day(self.today, new=41)]
        readings = [{"date": str(start - timedelta(days=1)), "followers": 1000}, {"date": str(self.today), "followers": 1071}]
        with self.respond(linksterr_account(days=days, readings=readings)) as get:
            self.assertEqual(linksterr.sync([self.sub]), 1)
        args, kwargs = get.call_args
        self.assertEqual(args[0], "https://linksterr.example/user-api/v1/agency/accounts/")
        self.assertEqual(kwargs["headers"], {"Authorization": "Bearer agency-test-token"})
        self.assertIn(("account", "instagram:brand"), kwargs["params"])
        self.assertIn(("since", str(start)), kwargs["params"])
        self.assertIn(("until", str(self.today)), kwargs["params"])
        rows = {s.date: s for s in SubscriptionStat.objects.filter(subscription=self.sub)}
        self.assertEqual(sorted(rows), [start, self.today])
        self.assertEqual((rows[start].new_followers, rows[start].visits, rows[start].confirms), (30, 420, 380))
        self.assertEqual(rows[start].countries, {"DE": {"impressions": 1, "visits": 2, "confirms": 3}})
        self.assertEqual(rows[self.today].followers, 1071)
        self.assertIsNone(rows[self.today].likes)  # Linksterr does not measure likes
        self.sub.refresh_from_db()
        self.assertEqual((self.sub.start_followers, self.sub.current_followers), (1000, 1071))
        self.assertIsNotNone(self.sub.stats_at)

    def test_shared_usernames_are_kept_for_the_package_period_and_shown_when_verified(self):
        start = self.today - timedelta(days=5)
        shared = [{"handle": "real.fan", "status": "exists", "date": str(self.today), "country": "it"},
                  {"handle": "made.up", "status": "missing", "date": str(self.today), "country": "IT"},
                  {"handle": "older", "status": "exists", "date": str(start - timedelta(days=30)), "country": "IT"},
                  {"handle": "<script>", "status": "exists", "date": str(self.today)},
                  {"handle": "odd", "status": "hacked", "date": str(self.today)}]
        with self.respond({**linksterr_account(days=[linksterr_day(self.today, new=3)]), "shared_usernames": shared}):
            linksterr.sync([self.sub])
        self.sub.refresh_from_db()
        self.assertEqual([(r["handle"], r["status"], r["country"]) for r in self.sub.shared_usernames],
                         [("real.fan", "exists", "IT"), ("made.up", "missing", "IT")])
        with self.respond(linksterr_account(days=[linksterr_day(self.today, new=3)])):   # older Linksterr: keep
            linksterr.sync([self.sub], force=True)
        self.sub.refresh_from_db()
        self.assertEqual(len(self.sub.shared_usernames), 2)
        self.client.force_login(self.user)
        with mock.patch("apps.growth.linksterr.sync", return_value=0):
            html = self.client.get(reverse("growth:account")).content.decode()
        self.assertIn("@real.fan", html)
        self.assertIn("https://www.instagram.com/real.fan/", html)
        self.assertNotIn("made.up", html)
        text = evidence.build(self.sub)["uncategorized_text"]
        self.assertIn("@real.fan (" + str(self.today) + ", IT)", text)
        self.assertNotIn("made.up", text)

    def test_settled_days_are_not_rewritten(self):
        old, recent = self.today - timedelta(days=4), self.today - timedelta(days=1)
        with self.respond(linksterr_account(days=[linksterr_day(old, new=30), linksterr_day(recent, new=30)])):
            linksterr.sync([self.sub])
        with self.respond(linksterr_account(days=[linksterr_day(old, new=55), linksterr_day(recent, new=55)])):
            linksterr.sync([self.sub], force=True)
        rows = dict(SubscriptionStat.objects.filter(subscription=self.sub).values_list("date", "new_followers"))
        self.assertEqual(rows, {old: 30, recent: 55})

    def test_fetches_at_most_every_ten_minutes_and_survives_outages(self):
        with self.respond(linksterr_account()) as get:
            linksterr.sync([self.sub])
            linksterr.sync([self.sub])
            self.assertEqual(get.call_count, 1)
            linksterr.sync([self.sub], force=True)
            self.assertEqual(get.call_count, 2)
        with mock.patch("apps.growth.linksterr.requests.get", side_effect=requests.ConnectionError("down")):
            self.assertEqual(linksterr.sync([self.sub], force=True), 0)
        with self.respond(status=500):
            self.assertEqual(linksterr.sync([self.sub], force=True), 0)

    def test_many_subscriptions_go_in_batches_within_linksterrs_limits(self):
        subs = [self.sub] + [AgencySubscription.objects.create(
            email=f"u{i}@example.com", handle=f"brand{i}", location="x", plan="starter", amount="79.99", status="active",
            started_at=timezone.now() - timedelta(days=500)) for i in range(120)]
        with self.respond(linksterr_account()) as get:
            linksterr.sync(subs)
        self.assertEqual(get.call_count, 2)
        for args, kwargs in get.call_args_list:
            params = kwargs["params"]
            self.assertLessEqual(sum(1 for k, _ in params if k == "account"), 100)
            self.assertIn(("since", str(self.today - timedelta(days=399))), params)

    def test_a_day_fetched_while_running_is_fetched_again_later(self):
        day = self.today - timedelta(days=3)
        with self.respond(linksterr_account(days=[linksterr_day(day, new=15)])):
            linksterr.sync([self.sub])
        SubscriptionStat.objects.filter(date=day).update(synced_at=timezone.now() - timedelta(days=3, hours=12))  # mid-day
        with self.respond(linksterr_account(days=[linksterr_day(day, new=45)])) as get:
            linksterr.sync([self.sub], force=True)
        self.assertEqual(SubscriptionStat.objects.get(date=day).new_followers, 45)
        self.assertIn(("since", str(day)), get.call_args.kwargs["params"])
        with self.respond(linksterr_account(days=[linksterr_day(day, new=99)])):
            linksterr.sync([self.sub], force=True)
        self.assertEqual(SubscriptionStat.objects.get(date=day).new_followers, 45)  # now settled

    def test_two_packages_of_one_account_never_count_a_day_twice(self):
        second = AgencySubscription.objects.create(
            user=self.user, email="me@example.com", handle="brand", location="x", plan="pro", amount="279.99",
            status="active", started_at=timezone.now() - timedelta(days=1))
        days = [linksterr_day(self.today - timedelta(days=n), new=10) for n in range(4)]
        with self.respond(linksterr_account(days=days)):
            linksterr.sync([self.sub, second])
        first_days = set(SubscriptionStat.objects.filter(subscription=self.sub).values_list("date", flat=True))
        second_days = set(SubscriptionStat.objects.filter(subscription=second).values_list("date", flat=True))
        self.assertFalse(first_days & second_days)
        self.assertEqual(len(first_days | second_days), 4)

    def test_a_bad_handle_or_a_failed_batch_does_not_stop_the_rest(self):
        odd = AgencySubscription.objects.create(email="x@example.com", handle="not valid!", location="x", plan="starter",
                                                amount="79.99", status="active", started_at=timezone.now())
        with self.respond(linksterr_account(days=[linksterr_day(self.today)])) as get:
            self.assertEqual(linksterr.sync([self.sub, odd]), 1)
        self.assertNotIn(("account", "instagram:not valid!"), get.call_args.kwargs["params"])

    @mock.patch("apps.growth.last_day.run_soon", new=mock.Mock())
    def test_linksterr_token_sees_only_paid_packages(self):
        AgencySubscription.objects.create(email="p@example.com", handle="unpaid", location="x", plan="starter",
                                          amount="79.99", status="pending")
        AgencySubscription.objects.create(email="o@example.com", handle="oldend", location="x", plan="starter", amount="79.99",
                                          status="canceled", started_at=timezone.now() - timedelta(days=200),
                                          canceled_at=timezone.now() - timedelta(days=120))
        r = self.client.get(reverse("growth:api_subscriptions") + "?status=active,pending,canceled",
                            HTTP_AUTHORIZATION="Bearer agency-test-token")
        self.assertEqual([s["handle"] for s in r.json()["subscriptions"]], ["Brand"])

    @override_settings(LINKSTERR_AGENCY_TOKEN="")
    def test_off_without_a_token(self):
        with mock.patch("apps.growth.linksterr.requests.get") as get:
            self.assertEqual(linksterr.sync([self.sub], force=True), 0)
        get.assert_not_called()

    def test_canceled_package_stops_at_its_last_day(self):
        AgencySubscription.objects.filter(pk=self.sub.pk).update(status="canceled", canceled_at=timezone.now() - timedelta(days=2))
        self.sub.refresh_from_db()
        last = (timezone.now() - timedelta(days=2)).date()
        # Late taps of people who saw the profile before it stopped do not make a new day.
        with self.respond(linksterr_account(days=[linksterr_day(last), {**linksterr_day(self.today), "impressions": 0}])):
            linksterr.sync([self.sub])
        self.assertEqual(list(SubscriptionStat.objects.filter(subscription=self.sub).values_list("date", flat=True)), [last])

    def test_dashboard_fetches_and_shows_what_they_gained(self):
        self.client.force_login(self.user)
        with self.respond(linksterr_account(days=[linksterr_day(self.today, new=41, visits=420)])) as get:
            html = self.client.get(reverse("growth:account") + "?lang=en").content.decode()
        get.assert_called_once()
        self.assertIn("+41", html)
        self.assertIn("Profile visits", html)
        self.assertIn("420", html)
        self.assertIn("Visits by country:", html)
        self.assertIn('data-region="DE">DE</span> <b>100%</b>', html)
        self.assertIn("These numbers come from our delivery system", html)
        self.assertNotIn("<span>Likes</span>", html)
        self.assertNotIn(">700<", html)  # impressions stay out of the customer's dashboard

    def test_youtube_package_is_fetched_and_shown_as_subscribers(self):
        AgencySubscription.objects.filter(pk=self.sub.pk).update(platform="youtube", handle="My-Channel")
        self.sub.refresh_from_db()
        self.assertEqual(linksterr.account_key(self.sub), "youtube:my-channel")
        self.client.force_login(self.user)
        account = linksterr_account("youtube:my-channel", days=[linksterr_day(self.today, new=41, visits=420)],
                                    readings=[{"date": str(self.today), "followers": 1500}],
                                    projection={"days": 30, "new_followers": 1230, "low": 1160, "high": 1290, "per_day": 41.0})
        with self.respond(account) as get:
            html = self.client.get(reverse("growth:account") + "?lang=en").content.decode()
        self.assertIn(("account", "youtube:my-channel"), get.call_args.kwargs["params"])
        self.assertEqual(SubscriptionStat.objects.get(subscription=self.sub).new_followers, 41)
        self.assertIn("Starter Creator · YouTube", html)
        self.assertIn("+41", html)
        for text in ("New subscribers", "Channel visits", "New subscribers so far", "Your channel now: 1,500 subscribers",
                     "on average about 1,230 new subscribers (1,160–1,290)", "Your channel and its videos must be public"):
            self.assertIn(text, html)
        self.assertNotIn("New followers", html)
        with self.respond(account):
            # A language without YouTube wording keeps its own general strings.
            self.assertIn(UI["de"]["acc_gained"], self.client.get(reverse("growth:account") + "?lang=de").content.decode())
            # One account with an Instagram and a YouTube package: each card in its own words, the totals in the general ones.
            AgencySubscription.objects.create(user=self.user, email="me@example.com", handle="brand", location="Berlin", plan="starter",
                                              amount="79.99", status="active", started_at=timezone.now() - timedelta(days=2))
            html = self.client.get(reverse("growth:account") + "?lang=en").content.decode()
        self.assertIn("New followers so far", html)
        self.assertIn("New subscribers", html)

    def test_the_30_day_projection_reaches_the_dashboard_and_the_admin(self):
        projection = {"days": 30, "new_followers": 1230, "low": 1160, "high": 1290, "per_day": 41.0}
        self.client.force_login(self.user)
        with self.respond(linksterr_account(days=[linksterr_day(self.today)], projection=projection)):
            html = self.client.get(reverse("growth:account") + "?lang=en").content.decode()
        self.assertIn("Next 30 days at today&#x27;s pace: on average about 1,230 new followers (1,160–1,290)", html)
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.projection, projection)
        boss = get_user_model().objects.create_superuser("boss", "boss@example.com", "pass-word-1")
        self.client.force_login(boss)
        self.assertContains(self.client.get(reverse("admin:growth_agencysubscription_changelist")), "~1.230 takipçi (1.160–1.290)")
        AgencySubscription.objects.filter(pk=self.sub.pk).update(status="canceled", canceled_at=timezone.now())
        self.client.force_login(self.user)
        with self.respond(linksterr_account(days=[linksterr_day(self.today)], projection=projection)):
            self.assertNotIn("Next 30 days", self.client.get(reverse("growth:account") + "?lang=en").content.decode())

    def test_staff_sees_a_customers_dashboard_read_only(self):
        SubscriptionStat.objects.create(subscription=self.sub, date=self.today, new_followers=41, visits=420)
        path = reverse("growth:view_as", args=[self.user.pk]) + "?lang=en"
        self.assertEqual(self.client.get(path).status_code, 302)  # signed out: to the admin login
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(path).status_code, 302)  # a customer cannot use it
        boss = get_user_model().objects.create_user("boss@example.com", "boss@example.com", "pass-word-1", is_staff=True)
        self.client.force_login(boss)
        self.assertEqual(self.client.get(path).status_code, 403)  # staff without the growth permission
        from django.contrib.auth.models import Permission
        boss.user_permissions.add(Permission.objects.get(codename="view_agencysubscription"))
        boss = get_user_model().objects.get(pk=boss.pk)
        self.client.force_login(boss)
        with self.respond(linksterr_account()):
            r = self.client.get(path)
        html = r.content.decode()
        self.assertEqual(r.status_code, 200)
        self.assertIn("me@example.com", html)
        self.assertIn("+41", html)
        self.assertIn("salt okunur", html)
        for action in ("growth:logout", "growth:billing"):
            self.assertNotIn(reverse(action), html)
        self.assertNotIn(reverse("growth:cancel", args=[self.sub.pk]), html)
        self.assertNotIn("csrfmiddlewaretoken", html)  # no form at all
        self.assertIn("no-cache", r["Cache-Control"])
        self.assertFalse(AccountActivity.objects.filter(user=self.user, kind="dashboard").exists())
        self.assertEqual(self.client.get(reverse("growth:view_as", args=[9999])).status_code, 404)

    def test_admin_lists_link_to_the_read_only_dashboard(self):
        Customer.objects.create(user=self.user, lang="de")
        boss = get_user_model().objects.create_superuser("boss", "boss@example.com", "pass-word-1")
        self.client.force_login(boss)
        link = reverse("growth:view_as", args=[self.user.pk])
        self.assertContains(self.client.get(reverse("admin:growth_customer_changelist")), f"{link}?lang=de")
        self.assertContains(self.client.get(reverse("admin:growth_agencysubscription_changelist")), link)

    def test_stats_api_updates_only_the_fields_sent(self):
        SubscriptionStat.objects.create(subscription=self.sub, date=self.today, new_followers=40, impressions=700, visits=420)
        with override_settings(GROWTH_API_TOKEN="tok_test"):
            r = self.client.post(reverse("growth:api_stats"), json.dumps({"subscription_id": self.sub.pk, "date": str(self.today),
                                                                          "followers": 5000}),
                                 content_type="application/json", HTTP_AUTHORIZATION="Bearer tok_test")
        self.assertEqual(r.status_code, 200)
        row = SubscriptionStat.objects.get()
        self.assertEqual((row.followers, row.new_followers, row.impressions, row.visits), (5000, 40, 700, 420))


@override_settings(**MAIL)
class AccountTests(TestCase):
    def test_login_logout_and_bad_password(self):
        get_user_model().objects.create_user("me@example.com", "me@example.com", "pass-word-1")
        r = self.client.post(reverse("growth:login") + "?lang=en", {"email": "me@example.com", "password": "wrong-pass"})
        self.assertEqual(r.status_code, 400)
        r = self.client.post(reverse("growth:login") + "?lang=en", {"email": "ME@example.com", "password": "pass-word-1"})
        self.assertEqual(r["Location"], f"{reverse('growth:account')}?lang=en")
        self.assertEqual(self.client.get(r["Location"]).status_code, 200)
        self.client.post(reverse("growth:logout"), {"lang": "en"})
        self.assertEqual(self.client.get(reverse("growth:account")).status_code, 302)

    def test_login_ignores_offsite_next(self):
        get_user_model().objects.create_user("me@example.com", "me@example.com", "pass-word-1")
        r = self.client.post(reverse("growth:login"), {"email": "me@example.com", "password": "pass-word-1", "next": "https://evil.example/"})
        self.assertTrue(r["Location"].startswith(reverse("growth:account")))

    def test_password_reset(self):
        get_user_model().objects.create_user("me@example.com", "me@example.com", "pass-word-1")
        self.client.post(reverse("growth:reset") + "?lang=en", {"email": "me@example.com"})
        self.client.post(reverse("growth:reset") + "?lang=en", {"email": "nobody@example.com"})
        self.assertEqual(len(mail.outbox), 1)
        path = re.search(r"https?://[^/\s]+(/account/password/\S+)", mail.outbox[0].body).group(1)
        r = self.client.post(path, {"password": "brand-new-pass"})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(get_user_model().objects.get().check_password("brand-new-pass"))
        self.assertEqual(self.client.get(path).status_code, 200)  # used link now shows "invalid"

    def test_signup(self):
        r = self.client.post(reverse("growth:signup") + "?lang=en", {"email": "new@example.com", "password": "pass-word-1", "consent": "on"})
        self.assertEqual(r["Location"], f"{reverse('growth:account')}?lang=en&verify=sent")
        self.assertTrue(mail.outbox[0].subject.startswith("Confirm your email"))
        r = self.client.post(reverse("growth:signup") + "?lang=en", {"email": "new@example.com", "password": "pass-word-1", "consent": "on"})
        self.assertEqual(r.status_code, 400)


@override_settings(GOOGLE_OAUTH_CLIENT_ID="cid.apps.googleusercontent.com", GOOGLE_OAUTH_CLIENT_SECRET="GOCSPX-x", **MAIL)
class GoogleSignInTests(FreshCache, TestCase):
    def start(self, next_url="/en/tiktok-followers/#start"):
        r = self.client.get(reverse("growth:google") + "?lang=de&next=" + next_url.replace("#", "%23"))
        self.assertTrue(r["Location"].startswith("https://accounts.google.com/o/oauth2/v2/auth?"))
        self.assertIn("redirect_uri=http%3A%2F%2Ftestserver%2Faccount%2Fgoogle%2Fcomplete%2F", r["Location"])
        return self.client.session["google_oauth"]["state"]

    def complete(self, state, info):
        token = mock.Mock(json=mock.Mock(return_value={"access_token": "at"}))
        userinfo = mock.Mock(json=mock.Mock(return_value=info))
        with mock.patch("apps.growth.accounts.requests.post", return_value=token), \
             mock.patch("apps.growth.accounts.requests.get", return_value=userinfo):
            return self.client.get(reverse("growth:google_complete") + f"?state={state}&code=abc")

    def test_new_user_is_created_verified_and_sent_back(self):
        state = self.start()
        r = self.complete(state, {"email": "New@Gmail.com", "email_verified": True, "given_name": "Ada"})
        self.assertEqual(r["Location"], "/en/tiktok-followers/#start")
        user = get_user_model().objects.get(username="new@gmail.com")
        self.assertFalse(user.has_usable_password())
        self.assertTrue(user.customer.email_verified)
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_existing_account_signs_in(self):
        user = get_user_model().objects.create_user("me@gmail.com", "me@gmail.com", "pass-word-1")
        self.complete(self.start(), {"email": "me@gmail.com", "email_verified": True})
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)
        self.assertTrue(get_user_model().objects.get().check_password("pass-word-1"))

    def test_a_password_typed_before_the_address_was_confirmed_ends(self):
        """Somebody signs up with a stranger's address and a password of his own; later the stranger comes with Google."""
        stranger = self.client_class()
        stranger.post(reverse("growth:signup"), {"email": "me@gmail.com", "password": "not-the-owner-1", "consent": "on", "lang": "en"})
        self.assertEqual(stranger.get(reverse("growth:account")).status_code, 200)
        self.assertFalse(Customer.objects.get().email_verified)
        self.complete(self.start(), {"email": "me@gmail.com", "email_verified": True})
        user = get_user_model().objects.get()
        self.assertEqual((user.has_usable_password(), user.customer.email_verified), (False, True))
        self.assertEqual(self.client.get(reverse("growth:account")).status_code, 200)     # the owner is in
        self.assertEqual(stranger.get(reverse("growth:account")).status_code, 302)        # the other one is out
        # a confirmed owner who signs in with Google one day keeps the password
        user.set_password("the-owners-own-1")
        user.save()
        self.complete(self.start(), {"email": "me@gmail.com", "email_verified": True})
        self.assertTrue(get_user_model().objects.get().check_password("the-owners-own-1"))

    def test_bad_state_or_unverified_email_fails(self):
        self.start()
        r = self.complete("wrong", {"email": "x@gmail.com", "email_verified": True})
        self.assertIn("google=failed", r["Location"])
        r = self.complete(self.start(), {"email": "x@gmail.com", "email_verified": False})
        self.assertIn("google=failed", r["Location"])
        self.assertFalse(get_user_model().objects.exists())

    def test_button_shows_on_login_and_order_form(self):
        self.assertContains(self.client.get(reverse("growth:login") + "?lang=en"), "Continue with Google")
        self.assertContains(self.client.get(page_path("en", "main")), "Continue with Google")


@override_settings(GOOGLE_OAUTH_CLIENT_ID="cid.apps.googleusercontent.com", GOOGLE_OAUTH_CLIENT_SECRET="GOCSPX-x")
class GoogleOrderTests(FreshCache, TestCase):
    """Order details first, then "Continue with Google" instead of email + password."""

    def google_order(self, **extra):
        data = order_data(via="google", platform="tiktok", plan="pro", **extra)
        del data["email"], data["password"]
        r = self.client.post(reverse("growth:order"), data)
        self.assertTrue(r["Location"].startswith(reverse("growth:google") + "?lang=en&order=1&next="))
        self.client.get(r["Location"])
        state = self.client.session["google_oauth"]["state"]
        token = mock.Mock(json=mock.Mock(return_value={"access_token": "at"}))
        userinfo = mock.Mock(json=mock.Mock(return_value={"email": "fan@gmail.com", "email_verified": True}))
        with mock.patch("apps.growth.accounts.requests.post", return_value=token), \
             mock.patch("apps.growth.accounts.requests.get", return_value=userinfo):
            return self.client.get(reverse("growth:google_complete") + f"?state={state}&code=abc")

    @override_settings(**STRIPE_OFF)
    def test_request_mode_places_the_filled_in_order(self):
        r = self.google_order()
        sub = AgencySubscription.objects.get()
        self.assertEqual((sub.email, sub.platform, sub.handle, sub.plan, sub.status),
                         ("fan@gmail.com", "tiktok", "my.brand", "pro", "requested"))
        self.assertIn(f"sub={sub.pk}", r["Location"])
        self.assertNotIn("google_order", self.client.session)

    @override_settings(**STRIPE_ON)
    def test_payments_on_go_straight_to_stripe(self):
        session = SimpleNamespace(id="cs_g", url="https://checkout.stripe.com/c/pay/cs_g")
        with mock.patch("apps.growth.billing.create_checkout", return_value=session) as create:
            r = self.google_order()
        self.assertEqual((r.status_code, r["Location"]), (303, session.url))  # Google verified the email: no extra step
        self.assertEqual(create.call_args.args[0].plan, "pro")

    @override_settings(**STRIPE_OFF)
    def test_details_are_still_required(self):
        data = order_data(via="google", handle="")
        del data["email"], data["password"]
        r = self.client.post(reverse("growth:order"), data)
        self.assertEqual(r.status_code, 400)
        self.assertContains(r, 'name="email"', status_code=400)  # the email/password option is still there
        self.assertNotIn("google_order", self.client.session)

    @override_settings(**STRIPE_OFF)
    def test_plain_sign_in_does_not_place_an_abandoned_order(self):
        data = order_data(via="google")
        del data["email"], data["password"]
        self.client.post(reverse("growth:order"), data)  # went to Google, never came back
        self.client.get(reverse("growth:google") + "?lang=en")  # later: plain sign-in
        self.assertNotIn("google_order", self.client.session)


class MetaTests(SimpleTestCase):
    def test_no_two_pages_share_a_title_or_description(self):
        """Search engines read a shared description as duplicate content (the Nov 2026 site audit found 28 pairs)."""
        seen = {}
        for platform in PLATFORMS:
            for code, data in CONTENT[platform].items():
                pages = [(k, v) for k, v in data.items() if isinstance(v, dict) and "description" in v]
                pages += [(f"geo:{k}", v) for k, v in data.get("geo", {}).items()]
                for key, page in pages:
                    for field in ("title", "description"):
                        where = f"{code}/{platform}/{key}"
                        other = seen.setdefault((field, page[field]), where)
                        self.assertEqual(other, where, f"{field} shared by {other} and {where}")


class PromoTests(FreshCache, TestCase):
    """The promotion pages (apps/growth/promo.py): copy, page, sitemap, nav and the order flow back to them."""

    def test_every_promotion_language_passes_the_copy_check(self):
        from .promo import PROMO
        from .validate import check_promo

        self.assertTrue({"en", "tr", "de", "ru", "uk", "ro", "ar", "sv"} <= set(PROMO))
        self.assertNotIn("da", PROMO)   # the fallback test below needs a language without promotion pages
        for code in PROMO:
            with self.subTest(code=code):
                self.assertEqual(check_promo(code), [])

    def test_page_has_the_packages_form_network_numbers_and_publisher(self):
        from . import promo

        for code, platform in (("en", "instagram"), ("tr", "tiktok"), ("de", "instagram")):
            with self.subTest(code=code, platform=platform):
                path = promo.path(code, platform)
                html = self.client.get(path).content.decode()
                self.assertIn(f'<link rel="canonical" href="https://sterragency.com{path}">', html)
                self.assertIn('name="page" value="promo"', html)
                self.assertIn(f'name="platform" value="{platform}"', html)
                self.assertIn("$79.99", html)
                self.assertIn(promo.network(code)["people"], html)
                self.assertNotIn("Sterr Technologies", html)      # the company stands on the About page only
                self.assertIn(f'href="{company_page(code)["url"]}"', html)
                self.assertIn(promo.TRUSTPILOT_URL, html)
                self.assertEqual('name="googlebot" content="noindex"' in html, google.closed(path))
                self.assertEqual(html.count("noindex"), int(google.closed(path)))
                self.assertNotRegex(html.lower(), r"linksterr|\{people\}|\{countries\}|\{as_of\}")
                # A page kept out of Google names no other language either: the open pages don't link back to it
                for code_alt, url in google.open_alternates(promo.alternates(platform)):
                    self.assertEqual(f'hreflang="{code_alt}" href="https://sterragency.com{url}"' in html, not google.closed(path))

    def test_sitemap_nav_and_the_noindex_flag(self):
        from . import promo

        sitemap = self.client.get(reverse("core:sitemap_section", args=["promotion"])).content.decode()
        self.assertIn("https://sterragency.com/en/instagram-promotion/", sitemap)
        self.assertIn("https://sterragency.com/tiktok-reklam/", sitemap)
        self.assertIn(("Instagram promotion", "/en/instagram-promotion/"), followers_menu("en"))
        self.assertIn(("TikTok reklam", "/tiktok-reklam/"), followers_menu("tr"))
        with mock.patch.dict(promo.PROMO["de"], {"index": False}):
            html = self.client.get("/de/instagram-werbung/").content.decode()
            self.assertIn('content="noindex,follow"', html)
            self.assertNotIn('hreflang="de"', html.split("</head>")[0].replace('hreflang="de" href="https://sterragency.com/de/"', ""))
            self.assertNotIn(("de", "/de/instagram-werbung/"), promo.alternates("instagram"))
            from apps.core.views import growth_sitemap_urls
            self.assertNotIn("/de/instagram-werbung/", [row[0] for row in growth_sitemap_urls()])

    def test_follower_pages_link_to_their_promotion_page(self):
        """A card on the main pages, a small link on the others."""
        for path, promo_url, kind in (("/en/instagram-followers/", "/en/instagram-promotion/", "card reveal"),
                                      ("/tiktok-takipci/", "/tiktok-reklam/", "card reveal"),
                                      (page_path("de", "pricing", "instagram"), "/de/instagram-werbung/", "chip")):
            with self.subTest(path=path):
                self.assertIn(f'<a class="{kind}" href="{promo_url}">', self.client.get(path).content.decode())
        self.assertNotIn("-promotion/", self.client.get("/en/youtube-subscribers/").content.decode().split('class="grid grid-3 hub"')[1].split("</section>")[0])

    def test_an_invalid_order_shows_the_promotion_page_again(self):
        r = self.client.post(reverse("growth:order"), order_data(page="promo", plan="mega"))
        self.assertEqual(r.status_code, 400)
        self.assertTemplateUsed(r, "growth/promo.html")
        self.assertContains(r, "Instagram promotion ", status_code=400)
        # A language without a promotion page falls back to the follower page.
        r = self.client.post(reverse("growth:order"), order_data(lang="da", page="promo", plan="mega"))
        self.assertTemplateUsed(r, "growth/page.html")

    @override_settings(**STRIPE_ON)
    def test_checkout_cancel_and_google_go_back_to_the_promotion_page(self):
        user = get_user_model().objects.create_user("me@example.com", "me@example.com", "pass-word-1")
        Customer.objects.create(user=user, email_verified=True)
        self.client.force_login(user)
        data = order_data(lang="tr", platform="tiktok", page="promo")
        del data["email"], data["password"]
        session = SimpleNamespace(id="cs_test_1", url="https://checkout.stripe.com/c/pay/cs_test_1")
        with mock.patch("apps.growth.billing.create_checkout", return_value=session) as create:
            r = self.client.post(reverse("growth:order"), data)
        self.assertEqual(r.status_code, 303)
        self.assertEqual(create.call_args.args[2], "https://sterragency.com/tiktok-reklam/?canceled=1#start")
        with mock.patch("apps.growth.billing.create_checkout", side_effect=stripe.APIConnectionError("down")):
            r = self.client.post(reverse("growth:order"), data)
        self.assertEqual(r.status_code, 502)
        self.assertTemplateUsed(r, "growth/promo.html")
        self.client.logout()
        with override_settings(GOOGLE_OAUTH_CLIENT_ID="id", GOOGLE_OAUTH_CLIENT_SECRET="secret"):
            r = self.client.post(reverse("growth:order"), order_data(page="promo", via="google"))
        self.assertIn("next=/en/instagram-promotion/%23start", r["Location"])


@override_settings(**STRIPE_ON)
class SharedTablesTests(FreshCache, TestCase):
    """Another site of ours writes its customers into the same tables (models.OwnSite): one list in the admin, and
    everything else keeps to its own rows."""

    OTHER = "other-site.example"

    def setUp(self):
        super().setUp()
        self.user = get_user_model().objects.create_user("both@example.com", "both@example.com", "pass-word-1")
        Customer.objects.create(user=self.user, email_verified=True)
        fields = dict(user=self.user, email=self.user.email, location="Worldwide", plan="rising", amount=Decimal("149.99"), status="active",
                      phone="+441234567890", started_at=timezone.now() - timedelta(days=29), stripe_customer_id="cus_1")
        end = timezone.now() + timedelta(hours=20)
        self.mine = AgencySubscription.objects.create(handle="mine", stripe_subscription_id="sub_1", current_period_end=end, **fields)
        self.theirs = AgencySubscription.every_site.create(handle="theirs", stripe_subscription_id="sub_2", site=self.OTHER,
                                                           current_period_end=end, **fields)

    def boss(self):
        self.client.force_login(get_user_model().objects.create_superuser("boss", "boss@example.com", "x"))

    def event(self, event_id, event_type, obj, **at_stripe):
        body, header = signed({"id": event_id, "type": event_type, "data": {"object": obj}})
        with mock.patch("apps.growth.billing.retrieve_subscription", return_value=stripe_sub(**at_stripe)) as asked:
            r = self.client.post(reverse("growth:webhook"), body, content_type="application/json", HTTP_STRIPE_SIGNATURE=header)
        self.assertEqual((r.status_code, r.content), (200, b"ok"))
        return asked

    def untouched(self):
        before = AgencySubscription.every_site.filter(pk=self.theirs.pk).values().get()
        self.assertEqual({k: v for k, v in before.items() if getattr(self.theirs, k) != v}, {})
        self.assertEqual(mail.outbox, [])

    def test_pages_and_the_delivery_see_our_rows_only(self):
        self.assertEqual(list(AgencySubscription.objects.all()), [self.mine])
        self.assertEqual(list(self.user.growth_subscriptions.all()), [self.mine])
        with override_settings(LINKSTERR_AGENCY_TOKEN="agency-test-token"), mock.patch("apps.growth.api.last_day.run_soon"):
            r = self.client.get("/growth/api/subscriptions/?status=active,past_due,canceled", HTTP_AUTHORIZATION="Bearer agency-test-token")
        self.assertEqual([s["id"] for s in r.json()["subscriptions"]], [self.mine.pk])
        self.client.force_login(self.user)
        html = self.client.get(reverse("growth:account") + "?lang=en").content.decode()
        self.assertIn("@mine", html)
        self.assertNotIn("theirs", html)
        for name in ("cancel", "pay", "resume"):   # the number of a foreign package in the address opens nothing
            self.client.post(reverse(f"growth:{name}", args=[self.theirs.pk]))
        self.untouched()

    def test_the_emails_before_a_renewal_go_to_our_customers_only(self):
        with mock.patch("apps.growth.billing.retrieve_subscription",
                        side_effect=lambda pk: stripe_sub(sub_id=pk, items={"data": [{"current_period_end": int(self.mine.current_period_end.timestamp())}]})):
            AgencySubscription.every_site.update(current_period_end=self.mine.current_period_end.replace(microsecond=0))
            self.assertEqual((last_day.run(), last_day.run()), (1, 0))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("@mine", mail.outbox[0].body)
        AgencySubscription.every_site.update(current_period_end=timezone.now() + timedelta(days=2, hours=12), reminded_for=None)
        call_command("send_renewal_reminders", stdout=StringIO())
        self.assertEqual(["@mine" in m.body for m in mail.outbox], [True, True])

    def test_stripe_events_of_the_other_sites_packages_change_nothing(self):
        """The Stripe account is shared: its events arrive here too."""
        checkout = {"id": "cs_9", "mode": "subscription", "payment_status": "paid", "client_reference_id": str(self.theirs.pk),
                    "subscription": "sub_2", "success_url": f"{settings.SITE_URL}{reverse('growth:success')}?x",
                    "metadata": {"subscription_id": str(self.theirs.pk), "platform": "instagram", "plan": "rising", "handle": "theirs"}}
        self.event("evt_1", "checkout.session.completed", checkout, sub_id="sub_2")
        self.event("evt_2", "customer.subscription.updated", {"id": "sub_2", "object": "subscription"}, sub_id="sub_2", status="canceled")
        self.event("evt_3", "invoice.paid", {"id": "in_1", "subscription": "sub_2", "billing_reason": "subscription_cycle"}, sub_id="sub_2")
        self.event("evt_4", "invoice.payment_failed", {"id": "in_2", "subscription": "sub_2"}, sub_id="sub_2", status="past_due")
        self.event("evt_5", "invoice.upcoming", {"id": "in_3", "subscription": "sub_2"}, sub_id="sub_2")
        self.untouched()

    def test_a_dispute_of_the_other_site_is_theirs(self):
        obj = {"id": "dp_1", "object": "dispute", "amount": 14999, "reason": "fraudulent", "status": "needs_response"}
        with mock.patch("apps.growth.billing.dispute_subscription", return_value=("sub_2", "cus_other")), \
                mock.patch("apps.growth.billing.stage_evidence") as stage:
            self.event("evt_1", "charge.dispute.created", obj)
            self.assertFalse(Dispute.objects.exists())
            Dispute.objects.create(dispute_id="dp_1", subscription=self.theirs, amount="149.99", status="needs_response")   # they recorded it
            self.event("evt_2", "charge.dispute.closed", {**obj, "status": "lost"})
        stage.assert_not_called()
        self.assertEqual(Dispute.objects.get().status, "needs_response")
        self.untouched()

    def test_evidence_counts_the_visits_to_the_right_site(self):
        AccountActivity.objects.create(user=self.user, kind="login", ip="192.0.2.1")
        AccountActivity.objects.create(user=self.user, kind="login", ip="192.0.2.2", site=self.OTHER)
        self.assertIn("192.0.2.1", evidence.build(self.mine)["access_activity_log"])
        self.assertNotIn("192.0.2.2", evidence.build(self.mine)["access_activity_log"])

    def test_the_admin_has_all_customers_in_one_list_and_says_where_they_came_from(self):
        self.boss()
        changelist, theirs = reverse("admin:growth_agencysubscription_changelist"), reverse("admin:growth_agencysubscription_change", args=[self.theirs.pk])
        html = self.client.get(changelist).content.decode()
        for text in ("@mine", "@theirs", SITE_KEY, self.OTHER, f"https://{self.OTHER}{reverse('growth:view_as', args=[self.user.pk])}"):
            self.assertIn(text, html)
        only = self.client.get(changelist, {"site__exact": self.OTHER}).content.decode()
        self.assertIn("@theirs", only)
        self.assertNotIn("@mine", only)
        # Theirs can be read here, not changed: their emails and Stripe steps belong to that site.
        page = self.client.get(theirs)
        self.assertContains(page, f"https://{self.OTHER}{reverse('admin:growth_agencysubscription_evidence', args=[self.theirs.pk])}")
        self.assertNotContains(page, 'name="_save"')
        self.assertEqual(self.client.post(theirs, {"status": "canceled"}).status_code, 403)
        self.assertEqual(self.client.post(theirs.replace("change", "delete"), {"post": "yes"}).status_code, 403)
        with override_settings(LINKSTERR_AGENCY_TOKEN="agency-test-token"), mock.patch("apps.growth.linksterr.sync", return_value=1) as sync:
            self.client.post(changelist, {"action": "sync_linksterr", "_selected_action": [self.mine.pk, self.theirs.pk]})
            self.assertEqual(sync.call_args.args[0], [self.mine])
        self.client.post(changelist, {"action": "delete_selected", "_selected_action": [self.mine.pk, self.theirs.pk], "post": "yes"})
        self.assertEqual(AgencySubscription.every_site.count(), 2)
        self.assertContains(self.client.get(reverse("admin:growth_agencysubscription_change", args=[self.mine.pk])), 'name="_save"')
        for page in ("customer", "accountactivity", "dispute"):
            self.assertEqual(self.client.get(reverse(f"admin:growth_{page}_changelist")).status_code, 200)
        self.untouched()

    def test_the_dispute_list_can_be_read_site_by_site(self):
        self.boss()
        for name, sub in (("dp_mine", self.mine), ("dp_theirs", self.theirs)):
            Dispute.objects.create(dispute_id=name, subscription=sub, amount=10, status="needs_response", reason="fraudulent")
        page = reverse("admin:growth_dispute_changelist")
        html = self.client.get(page).content.decode()
        for part in ("dp_mine", "dp_theirs", f"?site={SITE_KEY}", f"?site={self.OTHER}"):
            self.assertIn(part, html)
        html = self.client.get(page, {"site": self.OTHER}).content.decode()
        self.assertEqual(("dp_mine" in html, "dp_theirs" in html), (False, True))

    def test_an_account_made_by_hand_opens_here(self):
        self.boss()
        by_hand = get_user_model().objects.create_user("hand@example.com", "hand@example.com")
        Customer.objects.create(user=by_hand, site="")
        html = self.client.get(reverse("admin:growth_customer_changelist")).content.decode()
        self.assertIn(f'href="{reverse("growth:view_as", args=[by_hand.pk])}?lang=', html)

    def test_the_phone_book_names_the_other_site(self):
        self.boss()
        html = self.client.get(reverse("admin:leads_phonebook_changelist")).content.decode()
        self.assertIn("@mine", html)
        self.assertIn(f"Rising Influencer · {self.OTHER}", html)

    def test_a_row_written_without_the_column_is_ours(self):
        """The version that runs while the migration goes out does not know the column."""
        table = AgencySubscription._meta.db_table
        columns = [c.column for c in AgencySubscription._meta.concrete_fields if c.column not in ("id", "site")]
        names = ", ".join(f'"{c}"' for c in columns)
        with connection.cursor() as cursor:
            cursor.execute(f'INSERT INTO "{table}" ({names}) SELECT {names} FROM "{table}" WHERE id = %s', [self.mine.pk])
        self.assertEqual(list(AgencySubscription.objects.values_list("site", flat=True)), [SITE_KEY, SITE_KEY])

    def test_a_new_column_does_not_stop_the_other_site(self):
        """It writes into these tables with the columns below. One it does not know yet must fill itself."""
        known = {
            Customer: "id user email_verified lang site created_at",
            AgencySubscription: "id site user email platform handle video_url location phone plan amount lang status started_at "
                                "current_period_end cancel_at_period_end canceled_at cancel_requested_at cancel_source reminded_for "
                                "last_day_for terms_accepted_at terms_version user_agent stripe_checkout_session_id "
                                "stripe_subscription_id stripe_customer_id start_followers current_followers stats_at projection "
                                "shared_usernames reconciled_target reconciled_delivered reconciled_at reconciliation_note notified "
                                "mail_error note ip source_page utm_source utm_medium utm_campaign gclid created_at updated_at",
            SubscriptionStat: "id subscription date followers new_followers likes comments impressions visits confirms countries synced_at",
            AccountActivity: "id user kind ip user_agent site at",
            Dispute: "id subscription dispute_id amount reason status due_by evidence_staged error created_at updated_at",
            StripeEvent: "id event_id type created_at",
        }
        for model, names in known.items():
            fields = {f.name: f for f in model._meta.concrete_fields}
            self.assertEqual(set(names.split()) - set(fields), set(), f"{model.__name__}: a column the other site writes to is gone")
            for name in set(fields) - set(names.split()):
                self.assertTrue(fields[name].null or fields[name].db_default is not models.NOT_PROVIDED, f"{model.__name__}.{name}: null=True or db_default")
