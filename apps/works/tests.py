from django.conf import settings
from django.test import TestCase
from django.urls import reverse

from .models import CaseStudy


class RetiredAddresses(TestCase):
    """An address that is gone leads to the page with the same subject, never to a 404 (owner, 2026-12-25)."""

    def test_old_stories_lead_in_one_step_to_an_open_page(self):
        for old, new in (("linksterr-saas-3000-kullanici", reverse("works:list")),
                         ("devrimbirikensipahi-yerel-seo", reverse("works:detail", args=["devrimbirikensipahi-klinik-sitesi"]))):
            with self.subTest(old=old):
                self.assertRedirects(self.client.get(f"/calismalarimiz/{old}/"), new, status_code=301)


class Covers(TestCase):
    """The pictures of the first works come with the code. The folder for uploads is empty after a deploy, so nothing may point there for them."""

    def test_covers_that_ship_with_the_code_are_static_files(self):
        shipped = {f.name for f in (settings.BASE_DIR / "static" / "img" / "works").iterdir()}
        ours = [c for c in CaseStudy.objects.exclude(cover="") if c.cover.name.rsplit("/", 1)[-1] in shipped]
        self.assertTrue(ours)
        for case in ours:
            with self.subTest(case=case.slug):
                self.assertIn("/img/works/", case.cover_src)
        self.assertNotContains(self.client.get(reverse("works:list")), 'src="/media/works/covers/')

    def test_an_uploaded_cover_keeps_its_own_address(self):
        self.assertEqual(CaseStudy(cover="works/covers/another.webp").cover_src, CaseStudy(cover="works/covers/another.webp").cover.url)
