"""The numbers behind the admin page "Googlebot raporu": where Google's requests went on each site, and when
Googlebot last looked at every page that Google gets."""
import json
import logging
import re
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import timedelta
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from django.core.cache import cache
from django.db.models import Max, Sum
from django.utils import timezone

from .models import CrawlHit

logger = logging.getLogger(__name__)

PERIODS = [(1, "Bugün"), (7, "7 gün"), (28, "28 gün"), (90, "90 gün")]
SITEMAPS = {site: f"https://{site}.com/sitemap.xml" for site in ("ipsterr", "proxysterr", "maskaproxy")}
SITEMAP_SECONDS = 3600
GOOGLEBOT = ("googlebot-mobile", "googlebot-desktop")    # the two that fetch pages for the search results
BOTS = {
    "googlebot-mobile": "Googlebot (mobil)", "googlebot-desktop": "Googlebot (masaüstü)", "googlebot-image": "Google Görseller",
    "googlebot-video": "Google Video", "google-inspection": "Search Console URL denetimi", "google-ads": "Google Ads",
    "google-other": "Google (diğer taramalar)", "google-service": "Google servisleri", "bingbot": "Bing",
    "oai-searchbot": "ChatGPT arama", "chatgpt-user": "ChatGPT (kullanıcı sordu)", "gptbot": "OpenAI eğitim botu", "claude": "Claude",
    "perplexity": "Perplexity", "meta-ai": "Meta AI", "applebot": "Apple", "amazonbot": "Amazon", "bytespider": "ByteDance",
    "ccbot": "Common Crawl", "yandex": "Yandex", "duckduckbot": "DuckDuckGo", "baidu": "Baidu", "petalbot": "Petal", "seznam": "Seznam",
}
# Where a page request went: (key, name, what it means)
STATES = [
    ("open", "Google'da kalan sayfalar", "bütçenin gitmesi gereken yer"),
    ("closed", "Google'a kapattığımız sayfalar", "Google noindex'i gördükçe azalır"),
    ("moved", "Yönlendirilen adresler (301)", "eski adresler, zamanla azalır"),
    ("gone", "Artık olmayan adresler (404, 410)", "zamanla azalır"),
    ("error", "Hatalar (5xx, 403, 429)", "sıfır olmalı"),
    ("other", "Diğer (giriş, sorgulu adresler)", "listede olmayan sayfalar"),
]
STATE_NAMES = {key: name for key, name, _ in STATES}
LINES = 60      # rows of the long tables
_LANGUAGE = re.compile(r"^[a-z]{2}(-[a-zA-Z]{2})?$")


def open_pages(site):
    """The paths Google gets on this site, from its sitemap. None when the sitemap could not be read."""
    if site == "sterragency":
        from apps.core.views import open_paths

        return open_paths()
    key = f"crawl-open-{site}"
    paths = cache.get(key)
    if paths is None:
        try:
            xml = _fetch(SITEMAPS[site])
            # A sitemap index: its first list holds the pages for Google, the others the pages closed to it
            first = ET.fromstring(xml).findtext("{*}sitemap/{*}loc")
            paths = sitemap_paths(_fetch(first.strip()) if first else xml)
        except Exception as error:  # noqa: BLE001
            logger.warning("crawl report: %s: %s", SITEMAPS[site], error)
            return None
        cache.set(key, paths, SITEMAP_SECONDS)
    return paths


def _fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; crawl report)"})
    with urllib.request.urlopen(request, timeout=8) as answer:
        return answer.read()


def sitemap_paths(xml):
    locations = (node.text or "" for node in ET.fromstring(xml).iterfind("{*}url/{*}loc"))
    return list(dict.fromkeys(urlsplit(url.strip()).path or "/" for url in locations))


@lru_cache(maxsize=1)
def keywords():
    """{site: {path: [searches the page is written for]}}, the list behind the keyword map."""
    file = Path(__file__).parent / "keywords.json"
    return json.loads(file.read_text()) if file.exists() else {}


def state_of(path, status, closed, opened):
    if status in (301, 302, 303, 307, 308):
        return "moved"
    if status in (404, 410):
        return "gone"
    if status >= 400:
        return "error"
    if closed:
        return "closed"
    return "open" if path in opened else "other"


def section_of(path):
    """The first part of the address, with the language in front of it: /ru/locations/"""
    parts = [part for part in path.split("?")[0].split("/") if part]
    if not parts:
        return "/"
    depth = 2 if len(parts) > 1 and _LANGUAGE.match(parts[0]) else 1
    return "/" + "/".join(parts[:depth]) + ("/…" if len(parts) > depth else "")


def build(site, days):
    today = timezone.localdate()
    since = today - timedelta(days=days - 1)
    rows = CrawlHit.objects.filter(site=site, day__gte=since)
    google = rows.filter(group="google").exclude(verified="n")
    paths = open_pages(site)
    opened = set(paths or ())
    words = keywords().get(site, {})

    # a 304 answer does not repeat the noindex header: the page is closed when another answer of it said so
    shut = set(CrawlHit.objects.filter(site=site, closed=True).values_list("path", flat=True).distinct())
    addresses, states, sections = [], Counter(), Counter()
    ms = pages = 0
    for row in google.filter(kind="page").values("path", "status", "closed").order_by().annotate(n=Sum("hits"), ms=Sum("ms_total"), last=Max("last_seen")):
        row["state"] = state_of(row["path"], row["status"], row["closed"] or (row["status"] == 304 and row["path"] in shut), opened)
        row["state_name"] = STATE_NAMES[row["state"]]
        addresses.append(row)
        states[row["state"]] += row["n"]
        sections[section_of(row["path"])] += row["n"]
        pages += row["n"]
        ms += row["ms"]
    addresses.sort(key=lambda row: (-row["n"], row["path"]))

    by_day = dict(google.values_list("day").order_by().annotate(n=Sum("hits")))
    top = max(by_day.values(), default=0) or 1
    calendar = [since + timedelta(days=offset) for offset in range(days)]

    seen = {}   # every visit we still have, not only those of the chosen period
    visits = CrawlHit.objects.filter(site=site, group="google", bot__in=GOOGLEBOT, kind="page").exclude(verified="n")
    for row in visits.values("path", "status").order_by().annotate(n=Sum("hits"), last=Max("last_seen")):
        page = seen.setdefault(row["path"].split("?")[0], {"n": 0, "last": None, "status": None})
        page["n"] += row["n"]
        if page["last"] is None or row["last"] > page["last"]:
            page.update(last=row["last"], status=row["status"])
    watched = [{"path": path, "words": words.get(path, []), **seen.get(path, {"n": 0, "last": None, "status": None})} for path in paths or ()]
    order = {path: number for number, path in enumerate(paths or ())}
    watched.sort(key=lambda page: (page["last"] is not None, -page["last"].timestamp() if page["last"] else 0, order[page["path"]]))

    total = google.aggregate(n=Sum("hits"))["n"] or 0
    others = rows.exclude(group="google", verified__in=["y", "-"]).values("bot", "group", "verified").order_by().annotate(n=Sum("hits"), last=Max("last_seen"))
    return {
        "site": site, "days": days, "since": since, "today": today,
        "first": CrawlHit.objects.filter(site=site).order_by("first_seen").values_list("first_seen", flat=True).first(),
        "total": total, "pages": pages, "different": len({row["path"] for row in addresses}), "average_ms": round(ms / pages) if pages else None,
        "states": [{"key": key, "name": name, "note": note, "n": states[key], "share": _share(states[key], pages)} for key, name, note in STATES],
        "open_share": _share(states["open"], pages),
        "wasted_share": _share(states["moved"] + states["gone"] + states["error"], pages),
        "calendar": [{"day": day, "n": by_day.get(day, 0), "height": round(100 * by_day.get(day, 0) / top)} for day in calendar] if days > 1 else [],
        "top": top,
        "bots": [{"name": BOTS.get(row["bot"], row["bot"]), "n": row["n"], "last": row["last"], "share": _share(row["n"], total)} for row in
                 google.values("bot").order_by().annotate(n=Sum("hits"), last=Max("last_seen")).order_by("-n")],
        "watched": watched, "sitemap_read": paths is not None, "looked_at": sum(1 for page in watched if page["last"]),
        "addresses": addresses[:LINES], "addresses_more": max(0, len(addresses) - LINES),
        "wasted": [row for row in addresses if row["state"] in ("moved", "gone", "error")][:LINES],
        "sections": [{"name": name, "n": n, "share": _share(n, pages)} for name, n in sections.most_common(12)],
        "others": sorted(({"name": BOTS.get(row["bot"], row["bot"]), "fake": row["group"] in ("google", "bing") and row["verified"] == "n",
                           "n": row["n"], "last": row["last"]} for row in others), key=lambda row: -row["n"]),
        "files": list(google.filter(kind="file").values("path").order_by().annotate(n=Sum("hits"), last=Max("last_seen")).order_by("-n")[:12]),
    }


def _share(part, whole):
    return round(100 * part / whole) if whole else 0
