"""Payments of the sites this one works for (settings.SERVED_SITES).

They sell through our Stripe account and keep their packages in our tables. Stripe tells this site about every payment of the
account; what belongs to one of them goes on to it at once, with the key both sites have (LINKSTERR_AGENCY_TOKEN). Only the
event's id is sent: the other site asks Stripe itself what happened, so nobody can make a payment up with the key alone. It
records the payment, writes to its customer and answers 200. Without that answer our webhook says 503 and Stripe sends the
event again, for up to three days; both sites know an event they have had.

Linksterr reads the paid packages of all of them from this site (api.subscriptions) and opens the campaigns."""
import logging
import threading

import requests
from django.conf import settings

from . import billing, linksterr
from .models import AgencySubscription

logger = logging.getLogger(__name__)

EVENT_PATH = "/growth/api/stripe-event/"
LIST_PATH = "/growth/api/subscriptions/"
TIMEOUT = (5, 20)   # it asks Stripe and sends its emails before it answers


def _headers():
    return {"Authorization": f"Bearer {settings.LINKSTERR_AGENCY_TOKEN}"}


def sites_of(event):
    """The served sites an event of our Stripe account is for: usually none."""
    kind, obj = event.get("type") or "", (event.get("data") or {}).get("object") or {}
    if kind.startswith("charge.dispute."):
        return list(settings.SERVED_SITES)   # a dispute names neither site nor package; rare, and each site knows its own
    details = (obj.get("parent") or {}).get("subscription_details") or obj.get("subscription_details") or {}
    marks = {**(details.get("metadata") or {}), **(obj.get("metadata") or {})}
    found = {site for site, served in settings.SERVED_SITES.items() if marks.get("site") == site or marks.get("app") == served["plan_app"]}
    if not found:
        packages = AgencySubscription.every_site.filter(site__in=settings.SERVED_SITES)
        if kind.startswith("checkout.session."):
            packages = packages.filter(stripe_checkout_session_id=obj.get("id") or "-")
        else:
            stripe_id = obj.get("id") if kind.startswith("customer.subscription.") else billing.invoice_subscription(obj)
            packages = packages.filter(stripe_subscription_id=stripe_id or "-")
        found = set(packages.values_list("site", flat=True))
    return [site for site in settings.SERVED_SITES if site in found]


def pass_on(event):
    """Hand an event to the site it is for. False: a site has not taken it, Stripe has to send it again."""
    sites = sites_of(event)
    if not sites:
        return True
    if not settings.LINKSTERR_AGENCY_TOKEN:
        logger.error("A payment event for %s can't be passed on: LINKSTERR_AGENCY_TOKEN is not set", ", ".join(sites))
        return False
    taken = True
    for site in sites:
        try:
            answer = requests.post(settings.SERVED_SITES[site]["url"] + EVENT_PATH, json={"id": event["id"]}, headers=_headers(), timeout=TIMEOUT)
            answer.raise_for_status()
            logger.info("%s took %s (%s)", site, event["id"], event["type"])
        except requests.RequestException as exc:
            logger.error("%s did not take %s (%s): %s", site, event["id"], event["type"], exc)
            taken = False
    if taken:
        linksterr.ping_soon()   # the package is in our list now: its campaign opens, pauses or ends
    return taken


def _wake(sites):
    for site in sites:
        try:
            requests.get(settings.SERVED_SITES[site]["url"] + LIST_PATH, headers=_headers(), timeout=(5, 60))
        except requests.RequestException as exc:
            logger.warning("%s could not be reached: %s", site, exc)


def wake_soon():
    """Linksterr comes to us every 15 minutes and not to them: each visit goes on to the sites with a running package,
    because it is also the clock of their "renews tomorrow" emails (last_day.py)."""
    sites = set(AgencySubscription.every_site.filter(site__in=settings.SERVED_SITES, status="active").values_list("site", flat=True))
    if sites and settings.LINKSTERR_AGENCY_TOKEN:
        threading.Thread(target=_wake, args=(sorted(sites),), daemon=True).start()
