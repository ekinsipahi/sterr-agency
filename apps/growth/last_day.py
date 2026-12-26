"""The email on the last day before a renewal: "renews tomorrow; to cancel, sign in here" (owner,
2026-12-26). It goes once per billing period, in the last 24 hours, next to the reminder 3 days before.

Stripe has no event for that day and this site has no scheduler, so the check rides on visits that always
come: Render's health check (core/health.py) and Linksterr, which reads the subscriptions list every 15
minutes (api.py). The command `send_renewal_reminders` does the same by hand or from a cron job."""
import logging
import threading

from django.core.cache import cache
from django.db import connection
from django.db.models import F, Q
from django.utils import timezone

from . import billing
from .constants import LAST_DAY
from .models import AgencySubscription
from .notifications import remind_last_day
from .views import STRIPE_STATUS, sync

logger = logging.getLogger(__name__)
PAUSE = 10 * 60   # seconds between two checks started by a visit


def due(now=None):
    """Running packages that renew within the next 24 hours and have not had this period's email."""
    now = now or timezone.now()
    return (AgencySubscription.objects.filter(status="active", cancel_at_period_end=False,
                                              current_period_end__gt=now, current_period_end__lte=now + LAST_DAY)
            .exclude(stripe_subscription_id="").exclude(email="")
            .filter(Q(last_day_for__isnull=True) | ~Q(last_day_for=F("current_period_end"))))


def _stripe_agrees(sub):
    """Asked right before the email leaves: someone who canceled at Stripe must never read "renews
    tomorrow", even if the message about it did not reach us. If Stripe has another picture we take
    it over and the next check decides anew; no answer means no email yet."""
    try:
        now = billing.retrieve_subscription(sub.stripe_subscription_id)
        if (STRIPE_STATUS.get(now.get("status")) == "active" and not billing.canceling(now)
                and billing.period_end(now) == sub.current_period_end
                and (billing.monthly_amount(now) or sub.amount) == sub.amount):
            return True
        sync(now, sub.pk)
    except Exception:
        logger.exception("Stripe could not be asked about subscription #%s", sub.pk)
    return False


def send(sub):
    """One package. The period is marked before the email leaves, so two workers never both send it;
    a failed email clears the mark and the next check tries again."""
    if not _stripe_agrees(sub):
        return False
    before = sub.last_day_for
    if not due().filter(pk=sub.pk, current_period_end=sub.current_period_end).update(last_day_for=sub.current_period_end):
        return False
    result, row = remind_last_day(sub), AgencySubscription.objects.filter(pk=sub.pk)
    if result:
        row.filter(mail_error__startswith="Son gün e-postası").update(mail_error="")   # it went after all
        return True
    row.update(last_day_for=before, mail_error=f"Son gün e-postası: {result.error}")   # shown in the admin
    return False


def run():
    return sum(send(sub) for sub in due())


def _background():
    try:
        run()
    except Exception:
        logger.exception("Last-day renewal emails failed")
    finally:
        connection.close()   # this thread's own; nobody else would close it


def run_soon():
    """run() without holding up the request, at most once every 10 minutes per worker."""
    if cache.add("growth:last-day", 1, PAUSE):
        threading.Thread(target=_background, daemon=True).start()
