import logging

from django.http import HttpResponse

from apps.growth import last_day

logger = logging.getLogger(__name__)


class HealthCheckMiddleware:
    """Answer /healthz before host validation and the HTTPS redirect, so Render's
    health checks pass whatever Host header or scheme they use. Render asks every few seconds,
    which makes it this site's clock: the "renews tomorrow" emails start from here (last_day.py)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == "/healthz":
            try:
                last_day.run_soon()
            except Exception:
                logger.exception("Last-day check could not start")
            return HttpResponse("ok", content_type="text/plain")
        return self.get_response(request)
