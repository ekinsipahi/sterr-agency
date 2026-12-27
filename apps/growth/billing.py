"""Stripe for the monthly influencer packages: Checkout in subscription mode and the customer
portal (card, invoices, cancel). Payments run only with GROWTH_PAYMENTS on and
STRIPE_SECRET_KEY set; otherwise subscriptions are taken as requests and the team
follows up by email."""
import json
import logging
from datetime import datetime, timezone as dt_timezone
from decimal import Decimal

import stripe
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

from . import gate, plan
from .constants import SITE_KEY

logger = logging.getLogger(__name__)

# Checkout UI languages Stripe supports; others fall back to the browser language.
STRIPE_LOCALES = {"en": "en", "tr": "tr", "de": "de", "nl": "nl", "fr": "fr", "it": "it", "es": "es", "pl": "pl",
                  "ru": "ru", "sv": "sv", "da": "da", "no": "nb", "ro": "ro"}
PORTAL_TAG = "sterr-growth"  # metadata.app of the portal configuration setup_stripe creates
THREE_D_SECURE = ("automatic", "any", "challenge")   # what Stripe knows (setting STRIPE_3DS)


def metadata(obj):
    """An API object's metadata as a plain dict (StripeObject isn't a dict in stripe-python 15)."""
    meta = getattr(obj, "metadata", None)
    return meta.to_dict() if hasattr(meta, "to_dict") else dict(meta or {})


def enabled():
    return bool(settings.GROWTH_PAYMENTS and settings.STRIPE_SECRET_KEY)


def connected():
    """Running packages can be managed and canceled, also while GROWTH_PAYMENTS is off (no new orders)."""
    return bool(settings.STRIPE_SECRET_KEY)


def _client():
    return stripe.StripeClient(settings.STRIPE_SECRET_KEY)


def lookup_key(platform, plan_key):
    return f"sterr_{platform}_{plan_key}_monthly_usd"


def price_id(platform, plan_key):
    """The monthly Stripe price created by `setup_stripe`, if its amount still matches
    plan.py ("" otherwise). Cached for an hour."""
    key = lookup_key(platform, plan_key)
    found = cache.get(f"stripe-price:{key}")
    if found is None:
        found = ""
        try:
            prices = _client().v1.prices.list(params={"lookup_keys": [key], "active": True, "limit": 1}).data
            if prices and prices[0].unit_amount == plan.cents(plan.PLAN_BY_KEY[plan_key]):
                found = prices[0].id
        except stripe.StripeError:
            logger.exception("Stripe price lookup failed for %s", key)
        cache.set(f"stripe-price:{key}", found, 60 * 60)
    return found


def _refused_cards(client, customer):
    """How often a card of this customer was refused within gate.REFUSED_WINDOW: every try is a charge of its own."""
    since = int((timezone.now() - gate.REFUSED_WINDOW).timestamp())
    charges = client.v1.charges.list(params={"customer": customer, "created": {"gte": since}, "limit": 100}).data
    return sum(charge.status == "failed" for charge in charges)


def _account_customer(client, email, account, purpose, customer=""):
    """The Stripe customer of an account, made before its first payment page: left alone Stripe makes a new one for every
    page, and the cards refused to one account would never add up. Raises gate.Refused when they do, over everything the
    account tried to buy. Found by our own marks, because other sites of ours share the Stripe account and may have a
    customer with the same address."""
    marks = {"site": SITE_KEY, "account": str(account)}
    found = {c.id: metadata(c) for c in client.v1.customers.list(params={"email": email, "limit": 100}).data}
    own = {key: noted for key, noted in found.items() if marks.items() <= noted.items()}
    if sum(_refused_cards(client, key) for key in {customer, *own} - {""}) >= gate.REFUSED_CARDS:
        raise gate.Refused("cards")
    return (customer or next((key for key, noted in own.items() if noted.get("for") == purpose), "")
            or client.v1.customers.create(params={"email": email, "metadata": {**marks, "for": purpose}}).id)


def _three_d_secure(usual):
    """STRIPE_3DS for every payment page; not set, each page asks for what it always asked for."""
    if settings.STRIPE_3DS and settings.STRIPE_3DS not in THREE_D_SECURE:
        logger.error("STRIPE_3DS must be one of %s; %s is used", ", ".join(THREE_D_SECURE), usual)
        return usual
    return settings.STRIPE_3DS or usual


def open_session(params, email, user=None, customer="", purpose="packages", three_d_secure="automatic"):
    """A Checkout session for a monthly subscription. Everything we sell opens its payment page here (behind
    gate.payment_page): for one Stripe customer per account and purpose, not after too many refused cards, and it closes
    after gate.PAGE_OPEN_FOR."""
    client = _client()
    if user is not None:
        try:
            customer = _account_customer(client, email, user.pk, purpose, customer)
        except stripe.PermissionError:   # a key with fewer rights: the shop goes on as it did without this
            logger.error("STRIPE_SECRET_KEY may not write customers or read charges: refused cards are not counted")
    return client.v1.checkout.sessions.create(params={
        "mode": "subscription",
        "expires_at": int((timezone.now() + gate.PAGE_OPEN_FOR).timestamp()),
        "payment_method_options": {"card": {"request_three_d_secure": _three_d_secure(three_d_secure)}},
        # The name and address typed at the payment go onto the customer, as Stripe does with one it makes itself.
        **({"customer": customer, "customer_update": {"name": "auto", "address": "auto"}} if customer
           else {"customer_email": email}),
        **params,
    })


def create_checkout(sub, success_url, cancel_url, customer="", note=""):
    """`note`: the renewal and cancel terms in the page's language, shown above the pay button.
    `customer`: the Stripe customer of the packages this account has paid for: one portal for all of them."""
    package = plan.PLAN_BY_KEY[sub.plan]
    name = f"{sub.get_plan_display()} · {sub.platform_name} · Sterr Agency"
    metadata = {"subscription_id": str(sub.pk), "platform": sub.platform, "handle": sub.handle, "plan": sub.plan}
    price = price_id(sub.platform, sub.plan)
    # The platform's own Stripe price when it exists (reports per product), else an inline one.
    line = {"quantity": 1, "price": price} if price else {"quantity": 1, "price_data": {
        "currency": "usd", "unit_amount": plan.cents(package), "recurring": {"interval": "month"},
        "product_data": {"name": name}}}
    params = {
        "line_items": [line],
        "client_reference_id": str(sub.pk),
        "success_url": success_url,
        "cancel_url": cancel_url,
        "locale": STRIPE_LOCALES.get(sub.lang, "auto"),
        "metadata": metadata,
        "subscription_data": {"metadata": metadata,
                              "description": f"{name} for @{sub.handle} ({sub.location[:80]})"},
    }
    if note:
        params["custom_text"] = {"submit": {"message": note[:1200]}}
    # 3D Secure whenever the card supports it ("any"): a fraud chargeback on an authenticated
    # payment is the card issuer's liability.
    return open_session(params, sub.email, user=sub.user, customer=customer, three_d_secure="any")


def retrieve_checkout(session_id):
    return _client().v1.checkout.sessions.retrieve(session_id)


def _plain(stripe_sub):
    """A Stripe subscription as a plain dict (the shape webhooks deliver). to_dict() keeps
    *_decimal fields as Decimal; webhooks send them as strings, so they become strings here too."""
    return json.loads(json.dumps(stripe_sub.to_dict(), default=str))


def retrieve_subscription(subscription_id):
    return _plain(_client().v1.subscriptions.retrieve(subscription_id))


def canceling(sub):
    """True when a subscription dict ends instead of renewing. Our own cancel button sets
    cancel_at_period_end. Stripe's portal sets cancel_at and leaves the other one False
    (flexible billing, what Checkout creates since API 2025-09-30). A cancel_at beyond this
    period means that it renews once more."""
    at, end = sub.get("cancel_at"), period_end(sub)
    return bool(sub.get("cancel_at_period_end") or (at and (end is None or at <= end.timestamp())))


def set_cancel(subscription_id, cancel):
    """Cancel at the end of the paid period (True) or take that back (False), whichever way
    it was canceled."""
    params = {"cancel_at_period_end": cancel}
    if not cancel:
        now = retrieve_subscription(subscription_id)
        if now.get("cancel_at") and not now.get("cancel_at_period_end"):
            params = {"cancel_at": ""}   # canceled in Stripe's portal
    return _plain(_client().v1.subscriptions.update(subscription_id, params=params))


def portal_configuration():
    """Id of the portal configuration setup_stripe made ("" = the account default)."""
    found = cache.get("stripe-portal-config")
    if found is None:
        found = ""
        try:
            for conf in _client().v1.billing_portal.configurations.list(params={"active": True, "limit": 100}).data:
                if metadata(conf).get("app") == PORTAL_TAG:
                    found = conf.id
                    break
        except stripe.StripeError:
            logger.exception("Stripe portal configuration lookup failed")
        cache.set("stripe-portal-config", found, 60 * 60)
    return found


def portal_url(customer, return_url, lang="en"):
    params = {"customer": customer, "return_url": return_url, "locale": STRIPE_LOCALES.get(lang, "auto")}
    conf = portal_configuration()
    if conf:
        params["configuration"] = conf
    return _client().v1.billing_portal.sessions.create(params=params).url


def period_end(sub):
    """current_period_end of a subscription dict, as an aware datetime. Newer API versions
    keep it on the subscription items, older ones on the subscription."""
    ts = sub.get("current_period_end")
    if ts is None:
        items = (sub.get("items") or {}).get("data") or []
        ts = items[0].get("current_period_end") if items else None
    return datetime.fromtimestamp(ts, tz=dt_timezone.utc) if ts else None


def canceled_on(sub):
    """When the customer canceled, by Stripe's clock (canceled_at of a subscription dict), or None. The news can
    reach us days later, and the bank gets this date in a dispute."""
    ts = sub.get("canceled_at")
    return datetime.fromtimestamp(ts, tz=dt_timezone.utc) if ts else None


def monthly_amount(sub):
    """The price of a subscription dict in dollars, or None (no price in it, or another currency)."""
    price = (((sub.get("items") or {}).get("data") or [{}])[0]).get("price") or {}
    return Decimal(price["unit_amount"]) / 100 if price.get("unit_amount") and price.get("currency") == "usd" else None


def invoice_subscription(invoice):
    """The subscription id of an invoice dict, in old and new API shapes."""
    sub = invoice.get("subscription")
    if not sub:
        sub = (((invoice.get("parent") or {}).get("subscription_details") or {}).get("subscription"))
    return sub if isinstance(sub, str) else (sub or {}).get("id", "")


def parse_event(payload: bytes, signature: str):
    """Verify the Stripe-Signature header and return the event as a plain dict."""
    stripe.WebhookSignature.verify_header(payload.decode("utf-8"), signature, settings.STRIPE_WEBHOOK_SECRET,
                                          tolerance=300)
    return json.loads(payload)


def dispute_subscription(dispute):
    """(Stripe subscription id, Stripe customer id) behind a dispute dict; either may be ""."""
    client, sub, customer = _client(), "", ""
    intent = dispute.get("payment_intent")
    try:
        if intent:  # charge → invoice payment → invoice → subscription (newer API versions)
            payments = client.v1.invoice_payments.list(
                params={"payment": {"type": "payment_intent", "payment_intent": intent}, "limit": 1}).data
            invoice = payments[0].invoice if payments else None
            if invoice:
                invoice = invoice if not isinstance(invoice, str) else client.v1.invoices.retrieve(invoice)
                sub = invoice_subscription(json.loads(json.dumps(invoice.to_dict(), default=str)))
        charge = dispute.get("charge")
        if charge:
            charge = client.v1.charges.retrieve(charge) if isinstance(charge, str) else charge
            customer = getattr(charge, "customer", None) or ""
            customer = customer if isinstance(customer, str) else getattr(customer, "id", "")
    except stripe.InvalidRequestError:   # nothing to follow there, and asking again would not change it
        logger.exception("Could not trace dispute %s", dispute.get("id"))
    # Any other error goes up: the webhook answers 500 and Stripe sends the dispute again.
    return sub, customer


def stage_evidence(dispute_id, evidence):
    """Save the evidence on the dispute without submitting it (the team checks and submits)."""
    _client().v1.disputes.update(dispute_id, params={"evidence": evidence, "submit": False})
