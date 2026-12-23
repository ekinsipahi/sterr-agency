import logging
import time

from django.conf import settings

from . import bots, recorder

logger = logging.getLogger(__name__)

TEST_AGENT = "crawl-log-test"   # a request with this User-Agent shows that the log runs; it is not stored


def client_ip(meta):
    """(IP, the header it came from). Cloudflare stands in front of Render and names the visitor itself."""
    if meta.get("HTTP_CF_CONNECTING_IP"):
        return meta["HTTP_CF_CONNECTING_IP"].strip(), "cf-connecting-ip"
    if meta.get("HTTP_X_FORWARDED_FOR"):
        return meta["HTTP_X_FORWARDED_FOR"].split(",")[0].strip(), "x-forwarded-for"
    return meta.get("REMOTE_ADDR", ""), "remote-addr"


def other_host(meta):
    """"//www.sterragency.com" when the crawler came to another name of the site, so that its redirects are not
    counted as visits to the page itself."""
    host = meta.get("HTTP_HOST", "").split(":")[0].lower()
    return f"//{host}" if host.startswith("www.") or host.endswith(".onrender.com") else ""


class CrawlLogMiddleware:
    """Counts what the crawlers of Google, Bing and the AI assistants ask for on this site (apps.crawl). People's
    visits pass through untouched."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        agent = request.META.get("HTTP_USER_AGENT", "")
        if TEST_AGENT in agent:
            response = self.get_response(request)
            response["X-Crawl-Log"] = f"on; ip from {client_ip(request.META)[1]}; release {settings.RELEASE or 'local'}"
            return response
        if bots.classify(agent) is None:
            return self.get_response(request)
        started = time.monotonic()
        response = self.get_response(request)
        try:
            recorder.add("sterragency", path=other_host(request.META) + request.get_full_path(), status=response.status_code, user_agent=agent,
                         ip=client_ip(request.META)[0], ms=round((time.monotonic() - started) * 1000),
                         content_type=response.get("Content-Type", ""), closed="noindex" in response.get("X-Robots-Tag", ""))
        except Exception:  # noqa: BLE001  (the log must never break a page)
            logger.exception("crawl log")
        return response
