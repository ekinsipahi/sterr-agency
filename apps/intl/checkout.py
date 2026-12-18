"""Buy a website + customer acquisition plan straight from the page (user decision, 2026-12-19): a "Start now"
button opens Stripe Checkout for a monthly subscription, instead of the long proposal form.

English plans only (USD, and the UK trades plan in GBP or USD). Turkish packages are + KDV and need an
invoice, so they keep the application form.

The growth webhook (apps.growth.views) receives these sessions too: it hands any session whose metadata.app
is APP to on_paid(), which saves the buyer as an IntlLead and emails the team.
"""
from django.conf import settings
from django.urls import reverse

from apps.growth import billing

APP = "sterr-agency-plan"
# key: (name shown on Stripe, {currency: monthly amount})
PLANS = {
    "spark": ("Spark", {"usd": 749}),
    "momentum": ("Momentum", {"usd": 1499}),
    "dominance": ("Dominance", {"usd": 2499}),
    "trades": ("Website + agency + customer acquisition", {"gbp": 599, "usd": 749}),
}
TIER_KEYS = ("spark", "momentum", "dominance")   # the order of the three tiers on the pricing block
SYMBOLS = {"usd": "$", "gbp": "£"}


def enabled(code):
    return code == "en" and billing.enabled()


def price(key, currency):
    """(name, amount) or None when the plan has no price in that currency."""
    name, prices = PLANS.get(key, (None, {}))
    return (name, prices[currency]) if currency in prices else None


def create_session(key, currency, back_path, source=""):
    """A Stripe Checkout session for a monthly plan; returns its URL."""
    name, amount = price(key, currency)
    meta = {"app": APP, "plan": key, "currency": currency, "lang": "en", "source_page": source[:300]}
    session = billing._client().v1.checkout.sessions.create(params={
        "mode": "subscription",
        "line_items": [{"quantity": 1, "price_data": {
            "currency": currency, "unit_amount": amount * 100, "recurring": {"interval": "month"},
            "product_data": {"name": f"Sterr Agency · {name}"}}}],
        "phone_number_collection": {"enabled": True},
        "billing_address_collection": "auto",
        "custom_fields": [{"key": "business", "type": "text", "label": {"type": "custom", "custom": "Business name"}}],
        "success_url": f"{settings.SITE_URL}{reverse('intl:thanks')}?lang=en&paid=1",
        "cancel_url": f"{settings.SITE_URL}{back_path}#pricing",
        "metadata": meta,
        "subscription_data": {"metadata": meta},
    })
    return session.url


def on_paid(session):
    """A paid plan checkout: save the buyer as a lead and tell the team."""
    from .models import IntlLead
    from .notifications import notify_intl_lead

    if session.get("payment_status") != "paid":
        return None
    meta = session.get("metadata") or {}
    details = session.get("customer_details") or {}
    business = next((f.get("text", {}).get("value") or "" for f in session.get("custom_fields") or [] if f.get("key") == "business"), "")
    found = price(meta.get("plan"), meta.get("currency"))
    name, amount = found or (meta.get("plan", "?"), 0)
    symbol = SYMBOLS.get(meta.get("currency"), "")
    lead = IntlLead.objects.create(
        lang="en", name=(details.get("name") or business or "?")[:100], email=details.get("email") or "",
        phone=(details.get("phone") or "")[:40], company=business[:120],
        country=((details.get("address") or {}).get("country") or "?")[:60],
        message=f"Stripe ile ödendi: {name}, {symbol}{amount}/ay (abonelik {session.get('subscription')})",
        quoted_price=f"{symbol}{amount}", usd_price=PLANS.get(meta.get("plan"), (None, {}))[1].get("usd"),
        source_page=(meta.get("source_page") or "")[:300],
    )
    notify_intl_lead(lead)
    return lead
