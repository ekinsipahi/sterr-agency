"""The one door to a Stripe payment page. Every way that ends there comes through payment_page(): the order form, the
order placed with Google, "Start now" in the account, the link in the confirmation email and the website plans
(apps/intl/checkout.py). It opens for a signed-in account with a confirmed address, and only so often: whoever tries out
stolen cards needs many pages, a customer needs one or two. All its limits stand here."""
import logging
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import PermissionDenied

from apps.core.visitor import client_ip, network

from .constants import SITE_KEY
from .models import AccountActivity, Customer

logger = logging.getLogger(__name__)

# Payment pages opened, counted from their rows: neither a restart nor a second worker forgets them.
ACCOUNT_PER_HOUR, ACCOUNT_PER_DAY = 4, 8
ADDRESS_PER_HOUR = 6
SITE_PER_HOUR = 60   # all visitors together; a good day brings a handful of orders
# Cards refused to one account within this time: from so many on it gets no new page (billing.open_session asks Stripe).
REFUSED_CARDS, REFUSED_WINDOW = 3, timedelta(hours=24)
PAGE_OPEN_FOR = timedelta(minutes=45)   # then Stripe closes the page (30 minutes to 24 hours are possible)
MAILS_PER_HOUR = 10   # confirmation links sent to one account; counted in the cache, a restart forgets them

# The kind of an AccountActivity row for an opened payment page. Not among the model's choices: that would be a migration.
KIND = "checkout"

# Why there is no payment page now (?error= on the page the visitor is sent back to): the sentence, a key of the UI
# strings, and the status of a page that shows it right away.
SENTENCES = {"payment": ("err_payment", 502), "rate": ("err_rate", 429), "cards": ("err_cards", 429), "bot": ("err_bot", 400)}


class Refused(Exception):
    """No payment page now; `why` is a key of SENTENCES."""

    def __init__(self, why):
        super().__init__(why)
        self.why = why
        self.sentence, self.status = SENTENCES[why]


def confirmed(user):
    """The first payment waits for a confirmed address; with GROWTH_VERIFY_EMAIL off a signed-in account is enough."""
    return not settings.GROWTH_VERIFY_EMAIL or Customer.objects.filter(user=user, email_verified=True).exists()


def payment_page(request, create):
    """The address of a new payment page for the signed-in account; `create` opens it at Stripe. Raises Refused."""
    user = request.user
    if not (user.is_authenticated and user.is_active and confirmed(user)):
        raise PermissionDenied   # the views send these visitors to sign in or to confirm, nobody gets here
    # Written down before it is counted, so two requests at the same moment see each other.
    page = AccountActivity.objects.create(user=user, kind=KIND, ip=client_ip(request),
                                          user_agent=request.META.get("HTTP_USER_AGENT", "")[:300])
    try:
        _count(page)
        return create()
    except Exception as exc:
        page.delete()   # no page was opened
        if isinstance(exc, Refused):
            raise
        logger.exception("Stripe opened no payment page for account #%s", user.pk)
        raise Refused("payment") from exc


def _count(page):
    pages = AccountActivity.objects.filter(kind=KIND, site=SITE_KEY)
    hour = list(pages.filter(at__gt=page.at - timedelta(hours=1)).values_list("user_id", "ip"))
    if (sum(user_id == page.user_id for user_id, ip in hour) > ACCOUNT_PER_HOUR
            or sum(network(ip) == network(page.ip) for user_id, ip in hour) > ADDRESS_PER_HOUR
            or pages.filter(user_id=page.user_id, at__gt=page.at - timedelta(days=1)).count() > ACCOUNT_PER_DAY):
        logger.warning("Too many payment pages for account #%s from %s", page.user_id, page.ip)
        raise Refused("rate")
    if len(hour) > SITE_PER_HOUR:
        logger.error("PAYMENT PAGES CLOSED FOR NOW: %s opened within an hour, the limit is %s (apps/growth/gate.py)",
                     len(hour) - 1, SITE_PER_HOUR)
        raise Refused("payment")   # an honest customer may be among them: this sentence names WhatsApp
