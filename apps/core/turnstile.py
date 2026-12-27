"""Cloudflare Turnstile, the unseen bot check on every form that can lead to a payment, an account, a sign-in, an email
or a lead. The form includes partials/bot_check.html with its action (static/js/site.js loads the widget once somebody
touches the form), and its view asks passed(request, action) before it does anything.

On with both keys (TURNSTILE_SITE_KEY, TURNSTILE_SECRET_KEY): then no accepted token, no order. Off without them: the
forms go on with their own checks and limits, and announce() says so in the log when the server starts."""
import logging
import uuid
from urllib.parse import urlsplit

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

SITEVERIFY = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
FIELD = "cf-turnstile-response"   # the hidden field the widget adds to its form
TOKEN_MAX = 2048                  # signs, as Cloudflare documents it
TIMEOUT = 5                       # seconds, asked at most twice


def _test_key(key):
    """Cloudflare's public keys for trying it out: they pass (1x...), refuse (2x...) or ask (3x...) everybody."""
    return key[:2] in ("1x", "2x", "3x")


def _why_off():
    keys = {name: getattr(settings, name) for name in ("TURNSTILE_SITE_KEY", "TURNSTILE_SECRET_KEY")}
    if not all(keys.values()):
        return " and ".join(name for name, key in keys.items() if not key) + " not set"
    if settings.DEBUG and not all(map(_test_key, keys.values())):
        return "with DEBUG only Cloudflare's test keys (1x..., 2x..., 3x...) count"
    if not settings.DEBUG and any(map(_test_key, keys.values())):
        return "a test key of Cloudflare (1x..., 2x..., 3x...) checks nobody"
    return ""


def site_key():
    """The public key the forms show their widget with, "" while the check is off."""
    return "" if _why_off() else settings.TURNSTILE_SITE_KEY


def announce():
    """The line in the log when the server starts (config/wsgi.py)."""
    why = _why_off()
    if why:
        logger.error("NO BOT CHECK ON THE FORMS: %s. Orders, accounts and leads have only their own limits.", why)
    else:
        logger.info("Turnstile checks the forms")


def passed(request, action):
    """True when Cloudflare accepts the token this form came with, and always while the check is off."""
    if _why_off():
        return True
    token = request.POST.get(FIELD, "")
    if not token or len(token) > TOKEN_MAX:
        logger.warning("Turnstile: the form '%s' came without a token", action)
        return False
    answer = _ask(token)
    host = urlsplit(settings.SITE_URL).hostname
    if answer.get("success") is True and (_test_key(settings.TURNSTILE_SECRET_KEY) or (
            answer.get("hostname") in (host, f"www.{host}") and answer.get("action") == action)):
        return True
    codes = answer.get("error-codes") or []
    if "invalid-input-secret" in codes or "missing-input-secret" in codes:
        logger.error("TURNSTILE_SECRET_KEY IS WRONG: every form is refused until it is right or both keys are gone")
    logger.warning("Turnstile refused the form '%s': %s, made for '%s' on %s", action, codes, answer.get("action"),
                   answer.get("hostname"))
    return False


def _ask(token):
    """Cloudflare's answer to a token, {} when there is none. A token counts once: the same idempotency key makes a second
    question about it safe."""
    data = {"secret": settings.TURNSTILE_SECRET_KEY, "response": token, "idempotency_key": str(uuid.uuid4())}
    for _ in range(2):
        try:
            answer = requests.post(SITEVERIFY, data=data, timeout=TIMEOUT).json()
            if "internal-error" not in (answer.get("error-codes") or []):
                return answer
        except (requests.RequestException, ValueError, AttributeError) as exc:   # no answer, or no JSON object
            logger.warning("Turnstile did not answer: %s", type(exc).__name__)
    logger.error("TURNSTILE CANNOT BE REACHED: the form is refused")
    return {}
