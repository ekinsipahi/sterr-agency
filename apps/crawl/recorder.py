"""Counts crawler requests. They wait in memory and are written together by a background thread, so no page waits
for the database."""
import atexit
import logging
import re
import threading
from collections import OrderedDict
from datetime import datetime, timedelta, timezone as dt_timezone

from django.conf import settings
from django.db import IntegrityError, connection, transaction
from django.db.models import F
from django.utils import timezone

from . import bots
from .models import CrawlHit

logger = logging.getLogger(__name__)

FLUSH_AT = 40           # write as soon as this many wait
FLUSH_SECONDS = 45      # or this long after the first one
BUFFER_MAX = 3000       # the database is away: drop the rest instead of filling the memory
ROWS_PER_DAY = 2000     # per site for the real Google; further new addresses of that day share one row
ROWS_OTHERS = 1000      # per site for all other bots together, so that they never use up Google's share
KEEP_DAYS = 90          # the longest period of the report; the free database plan ends at 500 MB
REST = "(diğer adresler)"
SITES = {code for code, _ in CrawlHit.SITES}
_STATIC = re.compile(r"\.(?:js|mjs|css|map|png|jpe?g|webp|avif|gif|svg|ico|woff2?|ttf|otf|mp4|webm|json)$", re.I)
# Somebody's private link (confirm the e-mail, new password, back from the payment). Mail programs open these with a
# crawler's name (Outlook: BingPreview). Only "/account/*" is kept, never the token or the e-mail address in it.
_PRIVATE = re.compile(r"((?://[^/?]+)?(?:/[a-z]{2}(?:-[A-Z]{2})?)?/(?:account|growth|admin|dashboard|reset-password))(?:[/?].*)?", re.S)

_lock = threading.Lock()
_writing = threading.Lock()     # one write at a time: at most one extra database connection per worker
_buffer = []
_timer = None
_cleaned_on = None


def kind_of(path, content_type):
    bare = path.split("?")[0].lower()
    content_type = (content_type or "").lower()
    if bare.endswith((".xml", ".txt")):
        return "file"
    if _STATIC.search(bare) or content_type.startswith(("image/", "font/", "video/", "text/css")) or "javascript" in content_type:
        return "static"
    if content_type.startswith("text/html") or not content_type:
        return "page"
    return "other"


def add(site, *, path, status, user_agent, ip="", ms=0, content_type="", closed=False, at=None):
    """One request. Returns False when it is not from a crawler we log."""
    bot = bots.classify(user_agent)
    if (settings.CRAWL_LOG == "off" or site not in SITES or bot is None or not path.startswith("/") or not path.isprintable()
            or not 100 <= status <= 599):
        return False
    kind = kind_of(path, content_type)
    if kind == "static":    # one row per folder is enough: /_nuxt/*
        first = path.split("?")[0].strip("/").split("/")
        path = f"/{first[0]}/*" if len(first) > 1 else "/*"
    private = _PRIVATE.fullmatch(path)
    if private:
        path = private[1] + "/*"
    now = timezone.now()
    if at is None or abs(at - now) > timedelta(days=2):
        at = now
    hit = {"key": (site, timezone.localtime(at).date(), bot[0], bots.verify(bot[1], ip), status, path[:300]), "group": bot[1],
           "kind": kind, "closed": bool(closed) and kind == "page", "ms": max(0, min(ms, 120000)), "at": at}
    with _lock:
        if len(_buffer) >= BUFFER_MAX:
            return False
        _buffer.append(hit)
        full = len(_buffer) >= FLUSH_AT
    if settings.CRAWL_LOG == "on":
        _schedule(now=full)
    return True


def _schedule(now=False):
    global _timer
    with _lock:
        if _timer is not None:
            if not now:
                return
            _timer.cancel()
        _timer = threading.Timer(0 if now else FLUSH_SECONDS, _run)
        _timer.daemon = True
        _timer.start()


def _run():
    global _timer
    with _lock:
        _timer = None
    bots.renew_if_old()
    with _writing:
        try:
            flush()
        finally:
            connection.close()      # this thread's own connection


def _at_exit():
    """A deploy stops the worker: what still waits would be lost."""
    if _buffer and settings.CRAWL_LOG == "on":
        flush()


atexit.register(_at_exit)


def flush():
    """Writes what waits. Returns the number of requests written."""
    with _lock:
        batch, _buffer[:] = _buffer[:], []
    if not batch:
        return 0
    rows = OrderedDict()
    for hit in batch:
        row = rows.setdefault(hit["key"], {**hit, "hits": 0, "ms": 0, "first": hit["at"], "last": hit["at"]})
        row["hits"] += 1
        row["ms"] += hit["ms"]
        row["first"], row["last"] = min(row["first"], hit["at"]), max(row["last"], hit["at"])
        row["closed"] = hit["closed"]
    written = 0
    try:
        full = set()
        for site, day in {key[:2] for key in rows}:
            kept = CrawlHit.objects.filter(site=site, day=day)
            google = kept.filter(group="google").exclude(verified="n").count()
            full |= {(site, day, True)} if google >= ROWS_PER_DAY else set()
            full |= {(site, day, False)} if kept.count() - google >= ROWS_OTHERS else set()
        for key, row in rows.items():
            written += _write(key, row, (*key[:2], row["group"] == "google" and key[3] != "n") in full)
        _clean()
    except Exception as error:  # noqa: BLE001  (a report is never worth an error on the site)
        logger.error("crawl log: %s", error)
    return written


def _write(key, row, full):
    names = dict(zip(("site", "day", "bot", "verified", "status", "path"), key))
    change = {"hits": F("hits") + row["hits"], "ms_total": F("ms_total") + row["ms"], "last_seen": row["last"], "closed": row["closed"]}
    if CrawlHit.objects.filter(**names).update(**change):
        return row["hits"]
    if full:
        names["path"] = REST
        if CrawlHit.objects.filter(**names).update(**change):
            return row["hits"]
    try:
        with transaction.atomic():
            CrawlHit.objects.create(**names, group=row["group"], kind=row["kind"], closed=row["closed"], hits=row["hits"],
                                    ms_total=row["ms"], first_seen=row["first"], last_seen=row["last"])
    except IntegrityError:      # the other worker process was faster
        CrawlHit.objects.filter(**names).update(**change)
    return row["hits"]


def _clean():
    global _cleaned_on
    today = timezone.localdate()
    if _cleaned_on != today:
        _cleaned_on = today
        CrawlHit.objects.filter(day__lt=today - timedelta(days=KEEP_DAYS)).delete()


def moment(seconds):
    """A time stamp sent by another site, or None."""
    try:
        return datetime.fromtimestamp(float(seconds), tz=dt_timezone.utc)
    except (TypeError, ValueError, OverflowError, OSError):
        return None
