"""Which pages Google gets (apps/core/google.py). Since 2026-12-24 every page again (OpenToGoogle). The rule of
2026-12-22, English and Turkish with one full page per question, stays behind google.CLOSING and is tested with
the switch on (KeptOutOfGoogle), so that it can come back in one line."""
import re
from unittest import mock

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from apps.growth.constants import PACKAGE_PAGES
from apps.growth.content import CONTENT, creator_path, page_path, routes
from apps.growth.validate import fold
from apps.intl import offers
from apps.intl.content import SECTOR_KEYS
from apps.intl.content import page_path as intl_path
from apps.seo.cities import CITIES_ALPHA
from apps.seo.sectors import SECTORS
from apps.seo.services import CLUSTERS
from apps.works.models import CaseStudy

from . import google
from .views import CHANGED_ON, INDEXNOW_KEY, REMOVED_SECTION, _all_sections
from .written_on import CITIES, FIRST, HEADLINES, LIKES_COMMENTS, SECOND, WRITTEN_ON

META = '<meta name="googlebot" content="noindex">'


def merged_pages():
    return [(code, platform, page, target) for (code, platform), pages in google.MERGED.items() for page, target in pages.items()]


def sample_of_the_rule():
    """Pages of every group the rule of 2026-12-22 kept out of Google."""
    paths = [page_path(code, page, platform) for code in ("de", "ru", "ar", "az") for page in ("main", "agency")
             for platform in ("instagram", "tiktok")]
    paths += [page_path(code, page, platform) for code in ("en", "tr") for page in PACKAGE_PAGES
              for platform in ("instagram", "tiktok")]
    paths += ["/" + route for route, code, page, platform in routes() if page.startswith("geo:")]
    paths += [page_path(code, page, platform) for code, platform, page, _ in merged_pages()]
    paths += [creator_path(code, page) for code in google.OPEN_LANGS for page in google.CREATORS_MERGED]
    paths += [offers.path(code, key) for code in google.OPEN_LANGS for key in google.WEBSITE_MERGED]
    paths += [reverse("seo:city", args=[c.slug, CITIES_ALPHA[0].slug]) for c in CLUSTERS] + [reverse("seo:regions")]
    paths += [reverse("seo:sector", args=[s.slug]) for s in SECTORS] + [intl_path("en", f"sector:{key}") for key in SECTOR_KEYS]
    return paths


class OpenToGoogle(TestCase):
    """The owner, 2026-12-24: every page is open to Google again."""

    def setUp(self):
        cache.clear()       # the sitemaps are cached for an hour

    def test_the_switch_is_off(self):
        self.assertFalse(google.CLOSING)

    def test_no_page_of_the_old_rule_tells_googlebot_to_stay_away(self):
        for path in sample_of_the_rule():
            with self.subTest(path=path):
                self.assertTrue(google.was_closed(path))
                self.assertFalse(google.closed(path))
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, 'name="googlebot"')
                self.assertNotIn("X-Robots-Tag", response)
                self.assertContains(response, 'name="robots" content="index, follow')

    def test_the_regular_sitemaps_list_every_page_and_date_the_reopened_ones(self):
        self.assertNotIn(REMOVED_SECTION, self.client.get("/sitemap.xml").content.decode())
        self.assertEqual(self.client.get(reverse("core:sitemap_section", args=[REMOVED_SECTION])).status_code, 404)
        everything = {row[0] for rows in _all_sections().values() for row in rows()}
        listed = {}
        for name in _all_sections():
            body = self.client.get(reverse("core:sitemap_section", args=[name])).content.decode()
            for path, lastmod in re.findall(r"<url><loc>https?://[^/<]+([^<]+)</loc><lastmod>([^<]+)</lastmod>", body):
                listed[path] = lastmod
        self.assertEqual(set(listed), everything)
        reopened = {path for path in everything if google.was_closed(path)}
        self.assertGreater(len(reopened), 1300)
        self.assertGreater(len(everything - reopened), 100)
        # A page whose text changed carries the day of its last step. The first step is listed only for pages that never
        # left Google; no page stands in two lists or twice in one.
        self.assertLessEqual(set(WRITTEN_ON), everything)
        self.assertEqual(len(WRITTEN_ON), sum(map(len, (FIRST, SECOND, CITIES, HEADLINES, LIKES_COMMENTS))))
        self.assertFalse(set(FIRST) & reopened)
        self.assertEqual(listed["/en/instagram-followers/instagram-growth-agency/"], "2026-12-24")
        self.assertEqual(listed["/en/instagram-followers/should-you-buy-instagram-followers/"], "2026-12-25")
        self.assertEqual(listed["/en/tiktok-instant-vs-gradual/"], "2026-12-26")
        for path in ("/en/instagram-followers/", "/en/tiktok-packages/", "/en/custom-tiktok-comments/", reverse("core:terms")):
            self.assertEqual(listed[path], "2026-12-27", path)
        for path in ("/", "/en/about/", "/dental-tourism/"):
            self.assertEqual(listed[path], CHANGED_ON, path)
        for path, lastmod in listed.items():
            expected = WRITTEN_ON.get(path) or (google.REOPENED_ON if path in reopened else CHANGED_ON)
            self.assertEqual(lastmod, expected, path)

    def test_language_versions_name_each_other_again(self):
        german, english = page_path("de", "main", "instagram"), page_path("en", "main", "instagram")
        html = self.client.get(german).content.decode()
        alternates = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="https?://[^/"]+([^"]+)"', html))
        self.assertEqual((alternates.get("de"), alternates.get("en")), (german, english))
        body = self.client.get(reverse("core:sitemap_section", args=["instagram-followers"])).content.decode()
        entry = re.search(r"<url><loc>https?://[^/<]+%s</loc>.*?</url>" % re.escape(german), body)[0]
        self.assertIn(f'hreflang="en" href="https://sterragency.com{english}"', entry)

    def test_links_go_to_the_pages_themselves(self):
        for code, platform, page, _ in merged_pages():
            self.assertEqual(google.answered_by(code, page, platform), page)
        home = self.client.get(reverse("core:home")).content.decode()
        self.assertIn(f'href="{reverse("seo:sector", args=[SECTORS[0].slug])}"', home)
        self.assertIn(f'href="{reverse("seo:regions")}"', home)                       # footer: all 81 provinces
        case = CaseStudy.objects.create(title="Klinik", slug="ornek-klinik", client="X", sector="Klinik", summary="Özet.")
        self.assertContains(self.client.get(reverse("works:list")), f'href="{case.get_absolute_url()}"')


class KeptOutOfGoogle(TestCase):
    """The rule of 2026-12-22 with the switch on."""

    def setUp(self):
        cache.clear()       # the sitemaps are cached for an hour
        switch = mock.patch.object(google, "CLOSING", True)
        switch.start()
        self.addCleanup(cache.clear)
        self.addCleanup(switch.stop)

    def locs(self, section):
        body = self.client.get(reverse("core:sitemap_section", args=[section])).content.decode()
        return [re.sub(r"^https?://[^/]+", "", loc) for loc in re.findall(r"<loc>([^<]+)</loc>", body)]

    def test_closed_pages_open_for_people_and_tell_only_googlebot(self):
        for path in sample_of_the_rule():
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, META, count=1)
                self.assertEqual(response["X-Robots-Tag"], "googlebot: noindex")
                self.assertContains(response, 'name="robots" content="index, follow')     # Bing and ChatGPT keep it

    def test_every_page_in_the_regular_sitemaps_is_open_to_google(self):
        """Includes the home page, the service pages and the pages that sold through Google. In its text, an open
        page links only to open pages; the main follower pages add the packs and the countries for the others."""
        seen, landing = set(), {page_path(code, "main", platform) for platform in CONTENT for code in CONTENT[platform]}
        for name in _all_sections():
            for path in self.locs(name):
                seen.add(path)
                with self.subTest(path=path):
                    response = self.client.get(path)
                    self.assertEqual(response.status_code, 200)
                    self.assertNotContains(response, 'name="googlebot"')
                    self.assertNotIn("X-Robots-Tag", response)
                    html = response.content.decode()
                    for alt in re.findall(r'<link rel="alternate" hreflang="[^"]+" href="https?://[^/]+([^"]+)"', html):
                        self.assertFalse(google.closed(alt), alt)
                    main = re.search(r"<main.*?</main>", html, re.S)[0]
                    closed = {url for url in re.findall(r'href="(/[^"#?]*)', main) if google.closed(url)}
                    if path in landing:
                        closed = {url for url in closed if not self.is_pack_or_country(url)}
                    self.assertEqual(closed - {reverse("seo:regions")}, set())
        must = {"/", page_path("en", "main"), page_path("tr", "main"), page_path("en", "real", "instagram"),
                page_path("en", "real", "tiktok")} | {reverse("seo:cluster", args=[c.slug]) for c in CLUSTERS}
        self.assertEqual(must - seen, set())

    def is_pack_or_country(self, url):
        return any("/" + route == url and (page in PACKAGE_PAGES or page.startswith("geo:")) for route, _, page, _ in routes())

    def test_the_removal_sitemap_lists_exactly_the_closed_pages(self):
        everything = {row[0] for rows in _all_sections().values() for row in rows()}
        removed = self.locs(REMOVED_SECTION)
        self.assertEqual(set(removed), {path for path in everything if google.closed(path)})
        bare = sum(not case.has_story for case in CaseStudy.objects.filter(is_published=True))
        # languages, city pages and their list, packs (two of YouTube's), countries, merged follower pages, creators
        # guides, lead generation, industries, portfolio pages without a story
        self.assertEqual(len(removed), 904 + 324 + 1 + 22 + 10 + len(merged_pages()) + 4 + 2 + 12 + bare)
        self.assertEqual(len(merged_pages()), 65)
        self.assertIn(f"/sitemaps/{REMOVED_SECTION}.xml", self.client.get("/sitemap.xml").content.decode())

    def test_a_merged_page_leaves_only_when_another_page_answers_its_searches(self):
        """The page it moved into is open, and carries its searches: most words of its main phrases are there."""
        for code, platform, page, target in merged_pages():
            with self.subTest(code=code, platform=platform, page=page):
                self.assertEqual(google.answered_by(code, target, platform), target)        # no chain
                self.assertFalse(google.closed(page_path(code, target, platform)))
                text = " " + re.sub(r"\W+", " ", fold(str({k: v for k, v in CONTENT[platform][code][target].items()}))) + " "
                words = {w for phrase in CONTENT[platform][code]["keywords"][page] for w in re.findall(r"\w{4,}", fold(phrase))}
                found = {w for w in words if " " + w[:max(4, len(w) - 2)] in text}
                self.assertGreaterEqual(len(found) / len(words), 0.5, sorted(words - found))
        for code in google.OPEN_LANGS:
            for page in ("main", "packages", "likes", "comments", "guide_buy", "blog_views_money"):
                for platform in ("instagram", "tiktok"):
                    # Google preferred the English Instagram likes guide: it is the likes page now
                    kept = "blog_choose_likes" if (code, platform, page) == ("en", "instagram", "likes") else page
                    self.assertFalse(google.closed(page_path(code, kept, platform)), (code, kept, platform))

    def test_a_portfolio_page_opens_once_its_story_is_written(self):
        case = CaseStudy.objects.create(title="Klinik", slug="ornek-klinik", client="X", sector="Klinik", summary="Özet.")
        path, listed = case.get_absolute_url(), reverse("works:list")
        self.assertTrue(google.closed(path))
        self.assertNotContains(self.client.get(path), "Sorun, çözüm")
        self.assertContains(self.client.get(listed), 'id="ornek-klinik"')
        self.assertNotContains(self.client.get(listed), f'href="{path}"')
        case.challenge = "Hastalar siteyi bulamıyordu."
        case.save()
        self.assertFalse(google.closed(path))
        self.assertContains(self.client.get(path), "Hastalar siteyi bulamıyordu.")
        self.assertContains(self.client.get(listed), f'href="{path}"')

    def test_the_indexnow_file_names_and_holds_the_key(self):
        response = self.client.get(f"/{INDEXNOW_KEY}.txt")
        self.assertEqual((response.status_code, response.content.decode()), (200, INDEXNOW_KEY))
        self.assertRegex(INDEXNOW_KEY, r"^[0-9a-f]{32}$")

    def test_google_may_crawl_the_closed_pages_to_see_the_noindex(self):
        robots = self.client.get("/robots.txt").content.decode()
        for rule in re.findall(r"^Disallow: *(\S+)", robots, re.M):
            self.assertFalse(any(path.startswith(rule) for path in self.locs(REMOVED_SECTION)), rule)
