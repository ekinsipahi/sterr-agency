from django.test import TestCase
from django.urls import reverse


class RetiredAddresses(TestCase):
    """An address that is gone leads to the page with the same subject, never to a 404 (owner, 2026-12-25)."""

    def test_old_stories_lead_in_one_step_to_an_open_page(self):
        for old, new in (("linksterr-saas-3000-kullanici", reverse("works:list")),
                         ("devrimbirikensipahi-yerel-seo", reverse("works:detail", args=["devrimbirikensipahi-klinik-sitesi"]))):
            with self.subTest(old=old):
                self.assertRedirects(self.client.get(f"/calismalarimiz/{old}/"), new, status_code=301)
