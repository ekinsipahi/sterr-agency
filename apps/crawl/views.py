"""POST /api/crawl/ — ipsterr.com, proxysterr.com and maskaproxy.com report the crawler visits they get (their edge
function netlify/edge-functions/crawl-log.js), so that all sites are in one report.

Body: {"site": "ipsterr", "hits": [{"p": path, "s": status, "ua": User-Agent, "ip": IP, "ms": duration,
"c": content type, "x": closed to Google, "t": unix time}]}. With CRAWL_KEY set here and on those sites, the
header X-Crawl-Key must match; without it, the size, rate and rows-per-day limits hold."""
import hmac
import json

from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import bots, recorder
from .middleware import TEST_AGENT, client_ip

SENDERS = {"ipsterr", "proxysterr", "maskaproxy"}
BODY_MAX = 64 * 1024
HITS_MAX = 50
CALLS_PER_MINUTE = 1200     # per sending address


@csrf_exempt
@require_POST
def intake(request):
    if settings.CRAWL_KEY and not hmac.compare_digest(request.headers.get("X-Crawl-Key", "").encode(), settings.CRAWL_KEY.encode()):
        return JsonResponse({"error": "key"}, status=403)
    try:
        if int(request.META.get("CONTENT_LENGTH") or 0) > BODY_MAX:
            return JsonResponse({"error": "size"}, status=413)
        data = json.loads(request.body)
        site, hits = data["site"], data["hits"]
    except (ValueError, TypeError, KeyError):
        return JsonResponse({"error": "body"}, status=400)
    if site not in SENDERS or not isinstance(hits, list) or len(hits) > HITS_MAX:
        return JsonResponse({"error": "body"}, status=400)
    if _too_many(client_ip(request.META)[0]):
        return JsonResponse({"error": "rate"}, status=429)
    counted, tested = 0, []
    for hit in hits:
        if not isinstance(hit, dict):
            continue
        agent, ip = str(hit.get("ua") or "")[:400], str(hit.get("ip") or "")[:60]
        if TEST_AGENT in agent:     # shows that the way works; nothing is stored
            tested.append({"ip": "yes" if ip else "no", "google": bots.verify("google", ip), "closed": bool(hit.get("x"))})
            continue
        try:
            counted += recorder.add(site, path=str(hit["p"])[:300], status=int(hit["s"]), user_agent=agent, ip=ip, ms=int(hit.get("ms") or 0),
                                    content_type=str(hit.get("c") or "")[:80], closed=bool(hit.get("x")), at=recorder.moment(hit.get("t")))
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
    return JsonResponse({"ok": True, "n": counted, **({"test": tested} if tested else {})})


def _too_many(ip):
    key = f"crawl-rate-{ip}"
    cache.add(key, 0, 60)
    try:
        return cache.incr(key) > CALLS_PER_MINUTE
    except ValueError:      # expired in between
        return False
