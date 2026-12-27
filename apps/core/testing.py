"""Helpers for tests."""
from contextlib import contextmanager
from types import SimpleNamespace
from unittest import mock

from django.core.cache import cache

from . import google


@contextmanager
def closing():
    """The rule of 2026-12-22 switched on for a test: pages kept out of Google (apps/core/google.py)."""
    cache.clear()       # the sitemaps are cached for an hour
    with mock.patch.object(google, "CLOSING", True):
        yield
    cache.clear()


PAY_URL = "https://checkout.stripe.com/c/pay/cs_1"


@contextmanager
def stripe_mock(customers=(), refused=0):
    """Stripe as billing sees it, with these customers and so many cards refused to each: yields the patched
    billing._client. Nobody has asked Stripe anything as long as it was not called."""
    client = mock.Mock()
    v1 = client.v1
    v1.prices.list.return_value = v1.billing_portal.configurations.list.return_value = SimpleNamespace(data=[])
    v1.customers.list.return_value = SimpleNamespace(data=list(customers))
    v1.customers.create.return_value = SimpleNamespace(id="cus_new")
    v1.charges.list.return_value = SimpleNamespace(data=[SimpleNamespace(status="failed")] * refused + [SimpleNamespace(status="succeeded")])
    v1.checkout.sessions.create.return_value = SimpleNamespace(id="cs_1", url=PAY_URL)
    v1.billing_portal.sessions.create.return_value = SimpleNamespace(url="https://billing.stripe.com/p/x")
    with mock.patch("apps.growth.billing._client", return_value=client) as patched:
        yield patched
