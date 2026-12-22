from urllib.parse import urlsplit

from django.conf import settings
from django.http import HttpResponsePermanentRedirect

from . import google


class CanonicalHostMiddleware:
    """301 www.sterragency.com → sterragency.com (the host in SITE_URL), so Google
    sees one origin. Other hosts (localhost, health checks) pass through; the
    *.onrender.com host is served with noindex."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.canonical = urlsplit(settings.SITE_URL).hostname or ""

    def __call__(self, request):
        host = request.get_host().split(":")[0].lower()
        if self.canonical and host == f"www.{self.canonical}":
            return HttpResponsePermanentRedirect(f"{settings.SITE_URL}{request.get_full_path()}")
        response = self.get_response(request)
        if host.endswith(".onrender.com"):
            # Keep the Render preview host out of Google; only SITE_URL gets indexed.
            response["X-Robots-Tag"] = "noindex, nofollow"
        return response


class GoogleClosedMiddleware:
    """Sends X-Robots-Tag "googlebot: noindex" on the pages kept out of Google (apps.core.google). Only Googlebot:
    Bing and the AI assistants that search with it keep the pages."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if google.closed(request.path):
            response["X-Robots-Tag"] = "googlebot: noindex"
        return response
