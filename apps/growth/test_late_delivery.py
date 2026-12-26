"""What a paid period still owes is delivered after the cancellation (terms, 2a): those days are the customer's too."""
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from . import linksterr
from .evidence import delivery_log
from .models import AgencySubscription, SubscriptionStat
from .tests import MAIL, FreshCache, linksterr_account, linksterr_day


@override_settings(LINKSTERR_AGENCY_TOKEN="agency-test-token", LINKSTERR_API_URL="https://linksterr.example", **MAIL)
class LateDeliveryTests(FreshCache, TestCase):
    def setUp(self):
        super().setUp()
        self.user = get_user_model().objects.create_user("me@example.com", "me@example.com", "pass-word-1")
        self.today = timezone.now().date()
        self.sub = AgencySubscription.objects.create(
            user=self.user, email="me@example.com", handle="Brand", location="Berlin", plan="starter", amount="79.99",
            stripe_subscription_id="sub_1")
        self.cancel(self.sub, started=50, canceled=20)

    def respond(self, account):
        response = mock.Mock(status_code=200)
        response.json.return_value = {"day": "UTC", "accounts": [account]}
        return mock.patch("apps.growth.linksterr.requests.get", return_value=response)

    def cancel(self, sub, started, canceled):
        now = timezone.now()
        AgencySubscription.objects.filter(pk=sub.pk).update(status="canceled", started_at=now - timedelta(days=started),
                                                            canceled_at=now - timedelta(days=canceled))
        sub.refresh_from_db()

    def day(self, days_ago, **kw):
        return linksterr_day(self.today - timedelta(days=days_ago), **kw)

    def stored(self, sub=None):
        return sorted((self.today - d).days for d in SubscriptionStat.objects.filter(subscription=sub or self.sub).values_list("date", flat=True))

    def test_days_after_the_cancellation_count_while_the_profile_is_shown(self):
        days = [self.day(21, new=5), self.day(20, new=4), self.day(19, new=3), {**self.day(18, new=0), "impressions": 0}, self.day(0, new=6)]
        with self.respond(linksterr_account(days=days, readings=[{"date": str(self.today), "followers": 1500}])):
            self.assertEqual(linksterr.sync([self.sub], force=True), 1)
        self.assertEqual(self.stored(), [0, 19, 20, 21])
        self.sub.refresh_from_db()
        self.assertEqual((self.sub.gained, self.sub.current_followers), (18, 1500))
        self.assertIn(f"{self.today:%Y-%m-%d}: ", "\n".join(delivery_log(self.sub)))       # dispute evidence has them
        self.client.force_login(self.user)
        with self.respond(linksterr_account(days=days)):
            html = self.client.get(reverse("growth:account") + "?lang=en").content.decode()
        self.assertIn('<div class="stat__value">18</div>', html)

    def test_what_the_account_does_after_the_last_delivered_day_is_not_ours(self):
        readings = [{"date": str(self.today - timedelta(days=n)), "followers": f} for n, f in ((20, 1000), (18, 1010), (2, 9000))]
        with self.respond(linksterr_account(days=[self.day(20), self.day(18)], readings=readings)):
            linksterr.sync([self.sub], force=True)
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.current_followers, 1010)

    def test_a_delivery_that_starts_again_later_is_found_without_gaps(self):
        with self.respond(linksterr_account(days=[self.day(21), self.day(20)])):
            linksterr.sync([self.sub], force=True)
        with self.respond(linksterr_account(days=[self.day(n) for n in (9, 8, 7, 0)])) as get:
            linksterr.sync([self.sub], force=True)
        self.assertIn(("since", str(self.today - timedelta(days=20))), get.call_args.kwargs["params"])
        self.assertEqual(self.stored(), [0, 7, 8, 9, 20, 21])

    def test_a_new_package_of_the_same_account_takes_its_own_days(self):
        new = AgencySubscription.objects.create(
            user=self.user, email="me@example.com", handle="brand", location="Berlin", plan="starter", amount="79.99",
            status="active", started_at=timezone.now() - timedelta(days=3), stripe_subscription_id="sub_2")
        with self.respond(linksterr_account(days=[self.day(n) for n in (20, 5, 4, 3, 0)])):
            linksterr.sync([self.sub, new], force=True)
        self.assertEqual((self.stored(), self.stored(new)), ([4, 5, 20], [0, 3]))

    def test_the_daily_job_still_asks_for_them_months_later(self):
        self.cancel(self.sub, started=200, canceled=170)
        with self.respond(linksterr_account(days=[self.day(0)])):
            call_command("sync_linksterr", stdout=mock.Mock())
        self.assertEqual(self.stored(), [0])

