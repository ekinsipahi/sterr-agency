"""Buy a website + customer acquisition plan straight from the page (user decision, 2026-12-19): a "Start now"
button leads to Stripe Checkout for a monthly subscription, instead of the long proposal form.

Like the influencer packages it needs an account with a confirmed address (apps.growth.gate). The choice waits in the
session while the visitor opens an account or signs in, and it travels in the link of the confirmation email, which is
often opened on another device: whoever comes back signed in goes on to Stripe (go_on).

English plans only (USD, and the UK trades plan in GBP or USD). Turkish packages are + KDV and need an
invoice, so they keep the application form.

The growth webhook (apps.growth.views) receives these sessions too: it hands any session whose metadata.app
is APP to on_paid(), which saves the buyer as an IntlLead and emails the team.
"""
from django.conf import settings
from django.shortcuts import redirect
from django.urls import reverse

from apps.growth import billing, gate
from apps.growth.content import UI
from apps.growth.views import confirm_first, see_other

APP = "sterr-agency-plan"
KEPT = "website_plan"   # the session key of the chosen plan: {"plan": , "currency": , "back": the page it was chosen on}
# key: (name shown on Stripe, {currency: monthly amount})
PLANS = {
    "spark": ("Spark", {"usd": 749}),
    "momentum": ("Momentum", {"usd": 1499}),
    "dominance": ("Dominance", {"usd": 2499}),
    "trades": ("Website + agency + customer acquisition", {"gbp": 599, "usd": 749}),
}
TIER_KEYS = ("spark", "momentum", "dominance")   # the order of the three tiers on the pricing block
SYMBOLS = {"usd": "$", "gbp": "£"}
PAID = "Stripe ile ödendi:"   # how the message of a lead begins whose plan is paid (on_paid)


def enabled(code):
    return code == "en" and billing.enabled()


def price(key, currency):
    """(name, amount) or None when the plan has no price in that currency."""
    name, prices = PLANS.get(key, (None, {}))
    return (name, prices[currency]) if currency in prices else None


def valid(choice):
    """True for a choice that can be bought now."""
    return bool(choice) and enabled("en") and price(choice["plan"], choice["currency"]) is not None


def shown(choice):
    """The chosen plan as the sign-up page and the confirmation email name it: ("Momentum", "$1,499")."""
    name, amount = price(choice["plan"], choice["currency"])
    return name, f"{SYMBOLS[choice['currency']]}{amount:,}"


def kept(request):
    """The plan chosen in this session that still waits for an account or a confirmed address, or None."""
    choice = request.session.get(KEPT)
    return choice if valid(choice) else None


def go_on(request, choice):
    """The next step on the way to Stripe for the chosen plan: an account, a confirmed address, the payment page."""
    if not request.user.is_authenticated:
        return redirect(f"{reverse('growth:signup')}?lang=en&next={reverse('intl:checkout')}")
    if not gate.confirmed(request.user):
        return confirm_first(request, "en", plan=choice)
    try:
        url = gate.payment_page(request, lambda: create_session(request.user, choice))
    except gate.Refused as refused:
        return redirect(f"{choice['back']}?error={refused.why}#pricing")
    request.session.pop(KEPT, None)
    return see_other(url)


def refused_text(request):
    """Why 'Start now' has come back to the page (?error=, see go_on), or ''."""
    sentence, _ = gate.SENTENCES.get(request.GET.get("error"), ("", 0))
    return UI["en"].get(sentence, "")


def create_session(user, choice):
    """The address of a Stripe page for the chosen plan."""
    key, currency = choice["plan"], choice["currency"]
    name, amount = price(key, currency)
    meta = {"app": APP, "plan": key, "currency": currency, "lang": "en", "source_page": choice["back"][:300]}
    # A Stripe customer of its own for each currency: Stripe holds a customer to the currency of a running subscription,
    # and the billing page of the influencer packages must not list a plan.
    return billing.open_session({
        "line_items": [{"quantity": 1, "price_data": {
            "currency": currency, "unit_amount": amount * 100, "recurring": {"interval": "month"},
            "product_data": {"name": f"Sterr Agency · {name}"}}}],
        "phone_number_collection": {"enabled": True},
        "billing_address_collection": "auto",
        "custom_fields": [{"key": "business", "type": "text", "label": {"type": "custom", "custom": "Business name"}}],
        "success_url": f"{settings.SITE_URL}{reverse('intl:thanks')}?lang=en&paid=1",
        "cancel_url": f"{settings.SITE_URL}{choice['back']}#pricing",
        "metadata": meta,
        "subscription_data": {"metadata": meta},
    }, user.email, user=user, purpose=f"plan-{currency}").url


def bought(user, choice):
    """True when this account has paid for the plan: the link in the confirmation email works for 7 days and must not
    ask for the money again."""
    from .models import IntlLead

    name, _ = price(choice["plan"], choice["currency"])
    return IntlLead.objects.filter(email__iexact=user.email, message__startswith=f"{PAID} {name},").exists()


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
        message=f"{PAID} {name}, {symbol}{amount}/ay (abonelik {session.get('subscription')})",
        quoted_price=f"{symbol}{amount}", usd_price=PLANS.get(meta.get("plan"), (None, {}))[1].get("usd"),
        source_page=(meta.get("source_page") or "")[:300],
    )
    notify_intl_lead(lead)
    return lead
