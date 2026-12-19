"""Linksterr audience report in the agency admin (owner 2026-12-19): GET /user-api/v1/agency/audience/ with the
shared token, % of Linksterr traffic by language and country (apps/growth/linksterr.py::audience)."""
from unittest import mock

import requests
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from . import linksterr

REPORT = {"since": "2026-11-19", "until": "2026-12-19", "days": 30, "day": "UTC", "generated_at": "2026-12-19T15:00:00+00:00",
          "languages": [{"code": "en", "name": "English", "pct": 55.9}, {"code": "es", "name": "Spanish", "pct": 8.8},
                        {"code": "x", "name": "<b>bad</b>", "pct": 150}, "junk", {"code": "pt", "name": "Portuguese"}],
          "countries": [{"code": "IN", "name": "India", "pct": 12.4}]}


def respond(body=REPORT, status=200, error=None):
    response = mock.Mock(status_code=status)
    response.json.return_value = body
    response.raise_for_status.side_effect = None if status == 200 else requests.HTTPError(str(status))
    return mock.patch("apps.growth.linksterr.requests.get", return_value=response, side_effect=error)


@override_settings(LINKSTERR_AGENCY_TOKEN="agency-test-token", LINKSTERR_API_URL="https://linksterr.example/")
class AudienceTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_fetches_with_the_token_and_keeps_only_good_rows(self):
        with respond() as get:
            data = linksterr.audience()
        args, kwargs = get.call_args
        self.assertEqual(args[0], "https://linksterr.example/user-api/v1/agency/audience/")
        self.assertEqual(kwargs["headers"], {"Authorization": "Bearer agency-test-token"})
        self.assertEqual(data["languages"], [{"code": "en", "name": "English", "pct": 55.9},
                                             {"code": "es", "name": "Spanish", "pct": 8.8}])
        self.assertEqual(data["countries"], [{"code": "IN", "name": "India", "pct": 12.4}])
        self.assertEqual((data["since"], data["until"], data["days"]), ("2026-11-19", "2026-12-19", 30))

    def test_cached_for_an_hour_unless_forced(self):
        with respond() as get:
            linksterr.audience()
            linksterr.audience()
            self.assertEqual(get.call_count, 1)
            linksterr.audience(force=True)
            self.assertEqual(get.call_count, 2)

    def test_none_when_linksterr_cannot_be_read(self):
        with respond(status=403):
            self.assertIsNone(linksterr.audience())
        with respond(error=requests.ConnectionError("down")):
            self.assertIsNone(linksterr.audience())
        with respond(body=["not", "an", "object"]):
            self.assertIsNone(linksterr.audience())
        self.assertIsNone(cache.get(linksterr.AUDIENCE_CACHE))        # a failure is not cached

    @override_settings(LINKSTERR_AGENCY_TOKEN="")
    def test_off_without_the_token(self):
        with respond() as get:
            self.assertIsNone(linksterr.audience())
        get.assert_not_called()

    def test_admin_page_staff_only(self):
        url = reverse("admin:growth_agencysubscription_audience")
        self.assertEqual(self.client.get(url).status_code, 302)       # anonymous → admin login
        admin = get_user_model().objects.create_superuser("boss@example.com", "boss@example.com", "pass-word-1")
        self.client.force_login(admin)
        with respond():
            r = self.client.get(url)
        self.assertContains(r, "English")
        self.assertContains(r, "55,9%")   # Turkish admin: decimal comma
        self.assertContains(r, "India")
        self.assertNotContains(r, "<b>bad</b>")
        listing = self.client.get(reverse("admin:growth_agencysubscription_changelist"))
        self.assertContains(listing, url)

    def test_admin_page_when_linksterr_is_down(self):
        admin = get_user_model().objects.create_superuser("boss@example.com", "boss@example.com", "pass-word-1")
        self.client.force_login(admin)
        with respond(error=requests.ConnectionError("down")):
            self.assertContains(self.client.get(reverse("admin:growth_agencysubscription_audience")), "okunamadı")
