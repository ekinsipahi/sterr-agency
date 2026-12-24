import re

from django.test import TestCase
from django.urls import reverse
from django.utils.html import escape

from .cities import CITIES, CITIES_ALPHA
from .hubs import HUBS
from .services import CLUSTERS, city_page
from .turkish import genitive, locative, slugify_tr


class TurkishTests(TestCase):
    def test_suffixes(self):
        cases = {"İstanbul": "İstanbul'da", "İzmir": "İzmir'de", "Muş": "Muş'ta", "Kars": "Kars'ta",
                 "Tokat": "Tokat'ta", "Gaziantep": "Gaziantep'te", "Elazığ": "Elazığ'da", "Van": "Van'da"}
        for name, expected in cases.items():
            self.assertEqual(locative(name), expected)
        self.assertEqual(genitive("Ankara"), "Ankara'nın")
        self.assertEqual(genitive("Bingöl"), "Bingöl'ün")
        self.assertEqual(slugify_tr("Şanlıurfa"), "sanliurfa")
        self.assertEqual(slugify_tr("Iğdır"), "igdir")


class ProgrammaticSeoTests(TestCase):
    def test_81_unique_provinces(self):
        self.assertEqual(len(CITIES), 81)
        self.assertEqual(len({c.slug for c in CITIES}), 81)

    def test_meta_lengths_and_uniqueness(self):
        titles, descs = set(), set()
        for cl in CLUSTERS:
            for c in CITIES:
                p = city_page(cl, c)
                self.assertLessEqual(len(p["title"]), 60, p["title"])
                self.assertLessEqual(len(p["description"]), 158, p["description"])
                self.assertIn(c.name, p["title"])
                titles.add(p["title"])
                descs.add(p["description"])
        self.assertEqual(len(titles), len(CLUSTERS) * 81)
        self.assertEqual(len(descs), len(CLUSTERS) * 81)

    def test_city_page_renders(self):
        resp = self.client.get(reverse("seo:city", args=["sosyal-medya-ajansi", "izmir"]))
        self.assertContains(resp, "<h1")
        self.assertContains(resp, "İzmir Sosyal Medya Ajansı")
        self.assertContains(resp, '"@type":"FAQPage"')

    def test_unknown_city_404(self):
        resp = self.client.get("/sosyal-medya-ajansi/atlantis/")
        self.assertEqual(resp.status_code, 404)

    def test_sitemap_lists_the_service_page_and_its_city_pages(self):
        from django.core.cache import cache

        from apps.core.testing import closing

        cache.clear()
        body = self.client.get("/sitemaps/pages.xml").content.decode()
        self.assertEqual(len(re.findall(r"<loc>[^<]*/dijital-pazarlama-ajansi/", body)), 1 + len(CITIES_ALPHA))   # the hub and 81 provinces
        with closing():     # the rule of 2026-12-22: cities are kept out of Google
            body = self.client.get("/sitemaps/pages.xml").content.decode()
            self.assertEqual(len(re.findall(r"<loc>[^<]*/dijital-pazarlama-ajansi/", body)), 1)


class ServicePageTests(TestCase):
    """The four Turkish service pages carry what the city pages said (apps/seo/hubs.py)."""

    def test_each_service_page_has_its_own_text_and_questions(self):
        texts = {}
        for cl in CLUSTERS:
            hub = HUBS[cl.slug]
            html = self.client.get(reverse("seo:cluster", args=[cl.slug])).content.decode()
            with self.subTest(cl.slug):
                self.assertEqual(html.count('"@type":"FAQPage"'), 1)
                self.assertGreaterEqual(len(hub["faqs"]), 3)
                for question, answer in hub["faqs"]:
                    self.assertIn(escape(question), html)
                for _, name, _ in hub.get("cities", ()):
                    self.assertIn(f"<h3 class=\"h3\">{name} {cl.name.lower()}</h3>", html)
                self.assertNotRegex(str(hub).lower(), r"\bseo\b|garanti|ücretsiz|bedava|24 saat")
            texts[cl.slug] = {text for _, text in hub["cards"]} | {b for kind, b in hub["blocks"] if kind == "p"}
        for a in texts:
            for b in texts:
                self.assertTrue(a == b or not texts[a] & texts[b], (a, b))     # no paragraph on two service pages

    def test_a_service_page_does_not_list_the_cities(self):
        """81 links to city pages under one text is what made it a doorway."""
        for cl in CLUSTERS:
            html = self.client.get(reverse("seo:cluster", args=[cl.slug])).content.decode()
            links = {c.slug for c in CITIES if reverse("seo:city", args=[cl.slug, c.slug]) in html}
            self.assertEqual(links, set(), cl.slug)

    def test_the_city_cards_prefill_the_form(self):
        slugs = {c.slug for c in CITIES}
        for cl in CLUSTERS:
            for slug, _, _ in HUBS[cl.slug].get("cities", ()):
                self.assertIn(slug, slugs)
                self.assertContains(self.client.get(reverse("leads:apply"), {"il": slug}), "<form")
