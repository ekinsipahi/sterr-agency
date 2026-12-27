"""Payments of the sites we work for: passed on, asked for again, and their packages in Linksterr's list (relay.py)."""
from datetime import timedelta
from unittest import mock

import requests
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from . import relay
from .models import AgencySubscription
from .tests import STRIPE_ON, signed, stripe_sub

SHOP = "shop.example"
SERVED = {SHOP: {"url": "https://shop.example", "plan_app": "shop-plan", "name": "The Shop"}}


@override_settings(**{**STRIPE_ON, "LINKSTERR_AGENCY_TOKEN": "shared-key", "SERVED_SITES": SERVED})
class RelayTests(TestCase):
    def setUp(self):
        self.theirs = self.package(SHOP, "shopper", stripe_checkout_session_id="cs_shop", stripe_subscription_id="sub_shop")
        self.ours = self.package("sterragency.com", "brand", stripe_checkout_session_id="cs_1", stripe_subscription_id="sub_1")
        self.post = self.patched(requests, "post", return_value=mock.Mock(status_code=200, raise_for_status=lambda: None))
        self.ping = self.patched(relay.linksterr, "ping_soon")
        self.patched(relay.billing, "retrieve_subscription", side_effect=lambda stripe_id: stripe_sub(id=stripe_id))

    def patched(self, target, name, **kwargs):
        patcher = mock.patch.object(target, name, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def package(self, site, handle, **fields):
        now = timezone.now()
        return AgencySubscription.every_site.create(**{
            "site": site, "email": f"{handle}@example.com", "handle": handle, "location": "Berlin", "lang": "en", "plan": "rising", "amount": "149.99",
            "status": "active", "started_at": now, "current_period_end": now + timedelta(days=30), **fields})

    def send(self, event_type, obj, event_id="evt_9"):
        body, header = signed({"id": event_id, "type": event_type, "data": {"object": obj}})
        return self.client.post(reverse("growth:webhook"), body, content_type="application/json", HTTP_STRIPE_SIGNATURE=header)

    def test_what_is_theirs_goes_on_with_nothing_but_its_id(self):
        theirs = [
            ("checkout.session.completed", {"id": "cs_shop"}),
            ("checkout.session.completed", {"id": "cs_new", "metadata": {"site": SHOP}}),
            ("checkout.session.completed", {"id": "cs_plan", "metadata": {"app": "shop-plan"}}),
            ("invoice.paid", {"id": "in_1", "subscription": "sub_shop"}),
            ("invoice.payment_failed", {"id": "in_2", "parent": {"subscription_details": {"subscription": "sub_shop"}}}),
            ("invoice.payment_failed", {"id": "in_3", "parent": {"subscription_details": {"subscription": "sub_p", "metadata": {"app": "shop-plan"}}}}),
            ("customer.subscription.deleted", {"id": "sub_shop", "object": "subscription"}),
        ]
        for n, (event_type, obj) in enumerate(theirs):
            with self.subTest(event_type=event_type, obj=obj):
                self.post.reset_mock()
                self.assertEqual(self.send(event_type, obj, f"evt_{n}").status_code, 200)
                self.post.assert_called_once_with("https://shop.example/growth/api/stripe-event/", json={"id": f"evt_{n}"},
                                                  headers={"Authorization": "Bearer shared-key"}, timeout=relay.TIMEOUT)
        self.assertEqual(self.ping.call_count, len(theirs))
        self.theirs.refresh_from_db()
        self.assertEqual(self.theirs.status, "active")   # that site keeps its own package, we don't touch it

    def test_ours_and_strangers_stay_here(self):
        for n, (event_type, obj) in enumerate([
            ("checkout.session.completed", {"id": "cs_vpn", "metadata": {"site": "elsewhere.example"}}),
            ("checkout.session.completed", {"id": "cs_none"}),
            ("invoice.upcoming", {"id": "in_1", "subscription": "sub_elsewhere"}),
            ("customer.updated", {"id": "cus_1", "metadata": {"site": SHOP}}),   # nothing either of us acts on
        ]):
            self.assertEqual(self.send(event_type, obj, f"evt_{n}").status_code, 200)
        self.assertEqual(relay.sites_of({"type": "invoice.paid", "data": {"object": {"subscription": "sub_1"}}}), [])
        self.post.assert_not_called()

    def test_without_their_answer_stripe_sends_it_again(self):
        self.post.side_effect = requests.ConnectionError("asleep")
        with self.assertLogs("apps.growth.relay", "ERROR"):
            self.assertEqual(self.send("invoice.paid", {"id": "in_1", "subscription": "sub_shop"}).status_code, 503)
        self.ping.assert_not_called()
        self.post.side_effect = None
        again = self.send("invoice.paid", {"id": "in_1", "subscription": "sub_shop"})   # the same event, known to us by now
        self.assertEqual((again.status_code, again.content, self.post.call_count), (200, b"duplicate", 2))
        with override_settings(LINKSTERR_AGENCY_TOKEN=""), self.assertLogs("apps.growth.relay", "ERROR"):
            self.assertEqual(self.send("invoice.paid", {"id": "in_1", "subscription": "sub_shop"}).status_code, 503)

    def test_a_dispute_goes_to_everybody_it_could_be_for(self):
        self.assertEqual(relay.sites_of({"type": "charge.dispute.created", "data": {"object": {"id": "dp_1"}}}), [SHOP])

    def test_linksterr_reads_the_packages_of_all_of_them_here(self):
        self.package(SHOP, "", stripe_subscription_id="sub_3")                       # paid, its username is still missing
        self.package(SHOP, "notpaid", status="pending", started_at=None)
        self.package("stranger.example", "stranger", stripe_subscription_id="sub_4")
        with mock.patch.object(relay, "wake_soon") as wake, mock.patch("apps.growth.last_day.run_soon"):
            url = reverse("growth:api_subscriptions") + "?status=active,past_due,canceled"
            rows = self.client.get(url, HTTP_AUTHORIZATION="Bearer shared-key").json()["subscriptions"]
        self.assertEqual({r["handle"]: r["id"] for r in rows}, {"shopper": f"{self.theirs.pk} · The Shop", "brand": self.ours.pk})
        self.assertTrue(wake.called)

    def test_their_clock_runs_while_they_have_a_package(self):
        with mock.patch.object(relay.threading, "Thread") as thread:
            relay.wake_soon()
            self.assertEqual(thread.call_args.kwargs["args"], ([SHOP],))
            AgencySubscription.every_site.filter(site=SHOP).update(status="canceled")
            thread.reset_mock()
            relay.wake_soon()
            thread.assert_not_called()
        with mock.patch.object(requests, "get", side_effect=requests.ConnectionError("no")) as get, self.assertLogs("apps.growth.relay", "WARNING"):
            relay._wake([SHOP])
        self.assertEqual(get.call_args.args[0], "https://shop.example/growth/api/subscriptions/")
