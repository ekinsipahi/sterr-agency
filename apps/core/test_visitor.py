from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.urls import reverse

from apps.growth.content import ui_for
from apps.growth.models import AccountActivity

from .visitor import client_ip, limit_key


class AddressTests(SimpleTestCase):
    def ask(self, what=client_ip, **meta):
        return what(RequestFactory().get("/", **meta))

    def test_cloudflare_names_the_visitor(self):
        self.assertEqual(self.ask(HTTP_CF_CONNECTING_IP=" 203.0.113.9 ", HTTP_X_FORWARDED_FOR="198.51.100.1, 10.0.0.1"), "203.0.113.9")
        self.assertEqual(self.ask(HTTP_CF_CONNECTING_IP="2001:DB8::1"), "2001:db8::1")
        self.assertEqual(self.ask(HTTP_CF_CONNECTING_IP="::ffff:203.0.113.9"), "203.0.113.9")

    def test_what_the_sender_wrote_is_never_used(self):
        self.assertEqual(self.ask(HTTP_X_FORWARDED_FOR="198.51.100.1, 203.0.113.9"), "203.0.113.9")
        self.assertEqual(self.ask(HTTP_X_FORWARDED_FOR="198.51.100.1, not an address"), "127.0.0.1")

    def test_anything_but_an_address_is_left_out(self):
        self.assertEqual(self.ask(), "127.0.0.1")
        self.assertEqual(self.ask(HTTP_CF_CONNECTING_IP="<script>"), "127.0.0.1")
        self.assertIsNone(self.ask(REMOTE_ADDR=""))
        self.assertEqual(self.ask(limit_key, REMOTE_ADDR=""), "unknown")

    def test_an_ipv6_connection_counts_as_one(self):
        keys = {self.ask(limit_key, HTTP_CF_CONNECTING_IP=ip) for ip in ("2001:db8:1:2::1", "2001:db8:1:2:ffff::9")}
        self.assertEqual(len(keys), 1)
        self.assertNotIn(self.ask(limit_key, HTTP_CF_CONNECTING_IP="2001:db8:1:3::1"), keys)
        self.assertEqual(self.ask(limit_key, HTTP_CF_CONNECTING_IP="203.0.113.9"), "203.0.113.9")


class LimitTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = get_user_model().objects.create_user("buyer@example.com", "buyer@example.com", "right-pass-1")

    def sign_in(self, password, forged, ip="203.0.113.9"):
        return self.client.post(reverse("growth:login") + "?lang=en", {"email": "buyer@example.com", "password": password},
                                HTTP_CF_CONNECTING_IP=ip, HTTP_X_FORWARDED_FOR=f"{forged}, 10.0.0.1")

    def test_a_new_forwarded_address_each_time_does_not_dodge_the_limit(self):
        limit = ui_for("en", "instagram")["err_rate"]
        for n in range(10):
            self.assertNotContains(self.sign_in(f"guess-{n}", f"198.51.100.{n}"), limit, status_code=400)
        self.assertContains(self.sign_in("right-pass-1", "198.51.100.200"), limit, status_code=400)
        self.assertEqual(self.sign_in("right-pass-1", "198.51.100.200", ip="203.0.113.10").status_code, 302)

    def test_the_records_hold_the_real_address(self):
        self.sign_in("right-pass-1", "198.51.100.7")
        self.assertEqual(AccountActivity.objects.get(user=self.user, kind="login").ip, "203.0.113.9")
