"""The email on the last day before a renewal: "renews tomorrow; to cancel, sign in here" (owner,
2026-12-26). It goes once per billing period, in the last 24 hours, next to the reminder 3 days before.

Stripe has no event for that day and this site has no scheduler, so the check rides on a visit that
always comes: Linksterr reads the subscriptions list every 15 minutes (api.py). The command
`send_renewal_reminders` does the same by hand or from a cron job."""
import logging
import threading
from datetime import timedelta

from django.core.cache import cache
from django.db import close_old_connections
from django.db.models import F, Q
from django.utils import timezone

from .models import AgencySubscription
from .notifications import remind_last_day

logger = logging.getLogger(__name__)
WINDOW = timedelta(hours=24)
PAUSE = 10 * 60   # seconds between two checks started by a visit


def due(now=None):
    """Running packages that renew within the next 24 hours and have not had this period's email."""
    now = now or timezone.now()
    return (AgencySubscription.objects.filter(status="active", cancel_at_period_end=False,
                                              current_period_end__gt=now, current_period_end__lte=now + WINDOW)
            .exclude(stripe_subscription_id="").exclude(email="")
            .filter(Q(last_day_for__isnull=True) | ~Q(last_day_for=F("current_period_end"))))


def send(sub):
    """One package. The period is marked before the email leaves, so two workers never both send it;
    a failed email clears the mark and the next check tries again."""
    before = sub.last_day_for
    if not due().filter(pk=sub.pk, current_period_end=sub.current_period_end).update(last_day_for=sub.current_period_end):
        return False
    if remind_last_day(sub):
        return True
    AgencySubscription.objects.filter(pk=sub.pk).update(last_day_for=before)
    return False


def run():
    return sum(send(sub) for sub in due())


def _background():
    try:
        run()
    except Exception:
        logger.exception("Last-day renewal emails failed")
    finally:
        close_old_connections()


def run_soon():
    """run() without holding up the request, at most once every 10 minutes per worker."""
    if cache.add("growth:last-day", 1, PAUSE):
        threading.Thread(target=_background, daemon=True).start()
