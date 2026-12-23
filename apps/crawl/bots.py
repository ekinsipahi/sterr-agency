"""Which crawler is it, and is it really the one it says it is?

Google and Bing publish the IP ranges of their crawlers. bot_ips.json is the copy in the repository; each process
renews it once a day in the background. "y" = the IP is in the range, "n" = it is not (somebody else using the
name), "-" = no list for this bot, or only a proxy's IP is known. Same method as the dental tourism project."""
import ipaddress
import json
import logging
import re
import threading
import time
import urllib.request
from functools import lru_cache
from pathlib import Path

logger = logging.getLogger(__name__)

# (bot, group, pattern in the User-Agent); the first match wins
RULES = [(bot, group, re.compile(pattern, re.I)) for bot, group, pattern in (
    ("google-inspection", "google", r"google-inspectiontool"),
    ("googlebot-image", "google", r"googlebot-image"),
    ("googlebot-video", "google", r"googlebot-video"),
    ("google-ads", "google", r"adsbot-google|mediapartners-google"),
    ("google-other", "google", r"googleother|google-cloudvertexbot|storebot-google"),
    ("googlebot-mobile", "google", r"googlebot.*(android|mobile)|(android|mobile).*googlebot"),
    ("googlebot-desktop", "google", r"googlebot"),
    ("google-service", "google", r"apis-google|feedfetcher-google|google-read-aloud|google-site-verification|google-safety|google-pagerenderer"),
    ("bingbot", "bing", r"bingbot|bingpreview|msnbot|adidxbot"),
    ("oai-searchbot", "ai", r"oai-searchbot"),
    ("chatgpt-user", "ai", r"chatgpt-user"),
    ("gptbot", "ai", r"gptbot"),
    ("claude", "ai", r"claudebot|claude-user|claude-searchbot|anthropic-ai"),
    ("perplexity", "ai", r"perplexitybot|perplexity-user"),
    ("meta-ai", "ai", r"meta-externalagent|meta-externalfetcher"),
    ("applebot", "ai", r"applebot"),
    ("amazonbot", "ai", r"amazonbot"),
    ("bytespider", "ai", r"bytespider"),
    ("ccbot", "ai", r"ccbot"),
    ("yandex", "yandex", r"yandex\w*bot|yandexmobile|yandeximages|yandexrenderresources"),
    ("duckduckbot", "other", r"duckduckbot|duckassistbot"),
    ("baidu", "other", r"baiduspider"),
    ("petalbot", "other", r"petalbot"),
    ("seznam", "other", r"seznambot"),
)]
SOURCES = {
    "google": [f"https://developers.google.com/static/search/apis/ipranges/{name}.json" for name in
               ("googlebot", "special-crawlers", "user-triggered-fetchers", "user-triggered-fetchers-google")],
    "bing": ["https://www.bing.com/toolbox/bingbot.json"],
}
RENEW_SECONDS = 24 * 3600

_lock = threading.Lock()
_nets = {}
_renewal = {"at": 0.0, "running": False}


def classify(user_agent):
    """(bot, group), or None for people, SEO tools and everything else that is not logged."""
    for bot, group, pattern in RULES:
        if pattern.search(user_agent or ""):
            return bot, group
    return None


def _networks():
    if not _nets:
        with _lock:
            if not _nets:
                data = json.loads((Path(__file__).parent / "bot_ips.json").read_text())
                _nets.update({name: [ipaddress.ip_network(net) for net in nets] for name, nets in data.items()})
    return _nets


def _renew():
    try:
        for group, urls in SOURCES.items():
            fresh = set()
            for url in urls:
                request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (crawl log)"})
                with urllib.request.urlopen(request, timeout=10) as answer:
                    for prefix in json.loads(answer.read().decode())["prefixes"]:
                        fresh.add(ipaddress.ip_network(prefix.get("ipv4Prefix") or prefix.get("ipv6Prefix")))
            if len(fresh) >= 10:    # a half-empty answer must not turn real visits into fake ones
                _networks()[group] = sorted(fresh, key=str)
        verify.cache_clear()
    except Exception as error:  # noqa: BLE001
        logger.warning("crawl log: the bot IP lists could not be renewed: %s", error)
    finally:
        _renewal["running"] = False


def renew_if_old():
    if _renewal["running"] or time.time() - _renewal["at"] < RENEW_SECONDS:
        return
    _renewal.update(at=time.time(), running=True)
    threading.Thread(target=_renew, daemon=True).start()


@lru_cache(maxsize=8192)
def verify(group, ip):
    nets = _networks().get(group)
    if not nets or group == "cloudflare":
        return "-"
    try:
        address = ipaddress.ip_address((ip or "").strip())
    except ValueError:
        return "-"
    if any(address.version == net.version and address in net for net in nets):
        return "y"
    # Cloudflare stands in front of the sites. If its IP is all we got, the real one is unknown, not fake.
    return "-" if any(address.version == net.version and address in net for net in _networks()["cloudflare"]) else "n"
