"""Delivery numbers from Linksterr, where the promoted campaigns behind each package run.
GET {LINKSTERR_API_URL}/user-api/v1/agency/accounts/ with LINKSTERR_AGENCY_TOKEN (the same
token is set on Linksterr) returns, per account and UTC day: new followers (Linksterr's
calibrated count of real follows, never more than the profile visits), profile visits,
impressions, "Done" taps and countries, plus dated follower readings. The same for YouTube
(youtube:<handle>), where "followers" means subscribers.

sync() stores them in SubscriptionStat for the days the package ran, so the dashboard, the
admin and dispute evidence fill themselves. A day is settled once it was fetched after it
ended (UTC) and is FINAL_AFTER_DAYS old: from then on a customer never sees its number change
when Linksterr's rate moves. A day fetched while still running is fetched again later.

A canceled package can go on being delivered: what a paid period still owes is completed after the
cancellation (terms, 2a). Those days belong to the package too, as long as Linksterr really showed
the profile on them."""
import logging
import re
import threading
from datetime import datetime, time, timedelta, timezone as dt_timezone

import requests
from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date

from .models import AgencySubscription, SubscriptionStat

logger = logging.getLogger(__name__)

PATH = "/user-api/v1/agency/accounts/"
SYNC_PATH = "/user-api/v1/agency/sync/"
AUDIENCE_PATH = "/user-api/v1/agency/audience/"   # languages + countries of Linksterr traffic, % only
AUDIENCE_CACHE, AUDIENCE_SECONDS = "linksterr-audience", 3600
TIMEOUT = (3, 8)            # connect, read: the dashboard waits for this at most
FRESH_SECONDS = 10 * 60     # a subscription is fetched at most this often (unless forced)
FINAL_AFTER_DAYS = 2        # a day fetched after it ended is settled once it is this old
MAX_ACCOUNTS, MAX_DAYS = 100, 400   # Linksterr's limits per request
READING_LOOKBACK_DAYS = 14  # a follower reading this long before the package still counts as its start
LATE_LOOKBACK_DAYS = 60     # how far back a canceled package is searched for days delivered since its last row
FIELDS = ("new_followers", "visits", "impressions", "confirms")
# What Linksterr accepts: Instagram/TikTok usernames, YouTube handles (3-30, may hold "-"), no "@".
HANDLES = {"instagram": re.compile(r"[A-Za-z0-9._]{1,30}"), "tiktok": re.compile(r"[A-Za-z0-9._]{1,30}"),
           "youtube": re.compile(r"[A-Za-z0-9._-]{3,30}")}


def enabled():
    return bool(settings.LINKSTERR_AGENCY_TOKEN)


def account_key(sub):
    return f"{sub.platform}:{sub.handle.strip().lstrip('@').lower()}"


def _valid(sub):
    pattern = HANDLES.get(sub.platform)
    return pattern is not None and bool(pattern.fullmatch(sub.handle.strip().lstrip("@")))


def _utc_day(value):
    return value.astimezone(dt_timezone.utc).date()


def _canceled_day(sub):
    """The UTC day the subscription ended, None while it runs."""
    return _utc_day(sub.canceled_at) if sub.status == "canceled" and sub.canceled_at else None


def period(sub, today):
    """First and last UTC day that can hold deliveries of this subscription (Linksterr counts UTC days).
    After a cancellation only the days count on which the profile was still shown (see store)."""
    return _utc_day(sub.started_at), today


def _periods(subs, today):
    """{sub.pk: (start, end)} where several packages of one account never claim the same day:
    a day belongs to the package that started last on or before it."""
    by_account = {}
    for sub in subs:
        by_account.setdefault(account_key(sub), []).append(sub)
    out = {}
    for group in by_account.values():
        group.sort(key=lambda s: (s.started_at, s.pk))
        for sub, after in zip(group, group[1:] + [None]):
            start, end = period(sub, today)
            if after is not None:
                end = min(end, _utc_day(after.started_at) - timedelta(days=1))
            out[sub.pk] = (start, end)
    return out


def _day_end(day):
    return datetime.combine(day + timedelta(days=1), time.min, tzinfo=dt_timezone.utc)


def _settled(row, today):
    return (row.date < today - timedelta(days=FINAL_AFTER_DAYS)
            and row.synced_at is not None and row.synced_at >= _day_end(row.date))


def _since(sub, start, today):
    """The first day still worth fetching: the oldest day of the package that is not settled."""
    rows = list(sub.stats.filter(date__gte=start))
    if not rows:
        return start
    open_days = [r.date for r in rows if not _settled(r, today)]
    if _canceled_day(sub):      # delivery may have started again unnoticed: its rows have gaps
        open_days.append(max(max(r.date for r in rows), today - timedelta(days=LATE_LOOKBACK_DAYS)))
    return max(start, min(open_days + [today - timedelta(days=FINAL_AFTER_DAYS)]))


def fetch(accounts, since, until):
    """{account: Linksterr's account dict}. Raises requests/ValueError errors."""
    params = [("account", a) for a in accounts] + [("since", since.isoformat()), ("until", until.isoformat())]
    response = requests.get(settings.LINKSTERR_API_URL.rstrip("/") + PATH, params=params, timeout=TIMEOUT,
                            headers={"Authorization": f"Bearer {settings.LINKSTERR_AGENCY_TOKEN}"})
    response.raise_for_status()
    return {item["account"]: item for item in response.json()["accounts"]}


def _count(value):
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else 0


def _countries(value):
    if not isinstance(value, dict):
        return {}
    return {cc.upper(): {f: _count((numbers or {}).get(f)) for f in ("impressions", "visits", "confirms")}
            for cc, numbers in value.items()
            if isinstance(cc, str) and len(cc) == 2 and cc.isalpha() and isinstance(numbers, dict)}


def _projection(value):
    """Linksterr's 30-day projection, validated ({days, new_followers, low, high, per_day}) or None."""
    if not isinstance(value, dict) or not _count(value.get("days")):
        return None
    per_day = value.get("per_day")
    return {**{f: _count(value.get(f)) for f in ("days", "new_followers", "low", "high")},
            "per_day": float(per_day) if isinstance(per_day, (int, float)) and per_day >= 0 else 0.0}


def _readings(account):
    out = {}
    for reading in account.get("readings") or []:
        date = parse_date(str(reading.get("date", "")))
        if date is not None:
            out[date] = _count(reading.get("followers"))
    return sorted(out.items())


SHARED_STATUSES = {"exists", "missing", "pending", "unknown"}


def _shared(value, platform, start, end):
    """Usernames visitors typed after following (large accounts), validated and limited to [start, end]."""
    pattern = HANDLES.get(platform)
    out = []
    for item in value if isinstance(value, list) else []:
        if not isinstance(item, dict) or pattern is None:
            continue
        handle, status = str(item.get("handle", "")), item.get("status")
        date = parse_date(str(item.get("date", "")))
        if not pattern.fullmatch(handle) or status not in SHARED_STATUSES or date is None or not start <= date <= end:
            continue
        country = str(item.get("country", "")).upper()
        out.append({"handle": handle.lower(), "status": status, "date": date.isoformat(),
                    "country": country if re.fullmatch(r"[A-Z]{2}", country) else ""})
    return out[:2000]


def store(sub, account, today, start=None, end=None):
    """Write one account's days into the subscription's stats for [start, end] (default: the
    subscription's period). Returns the days written."""
    if start is None or end is None:
        start, end = period(sub, today)
    now = timezone.now()
    readings = _readings(account)
    written = 0
    canceled = _canceled_day(sub)
    with transaction.atomic():
        for day in account.get("days") or []:
            date = parse_date(str(day.get("date", "")))
            if date is None or not start <= date <= end:
                continue
            values = {f: _count(day.get(f)) for f in FIELDS}
            # Not shown that day: nothing of this package any more (a late tap alone does not make a day).
            if canceled and date > canceled and not values["impressions"]:
                continue
            values["countries"] = _countries(day.get("countries"))
            values["synced_at"] = now
            row, created = SubscriptionStat.objects.get_or_create(subscription=sub, date=date, defaults=values)
            if not created:
                if _settled(row, today):
                    continue
                for name, value in values.items():
                    setattr(row, name, value)
                row.save(update_fields=[*values])
            written += 1
        if canceled and canceled < end:       # over with its last delivered day: what the account does later is not ours
            last = SubscriptionStat.objects.filter(subscription=sub, date__lte=end).order_by("-date").first()
            end = max(canceled, last.date if last else canceled)
        # Follower readings are measurements: they go on their day's row even when it is settled.
        for date, followers in readings:
            if start <= date <= end:
                SubscriptionStat.objects.filter(subscription=sub, date=date).exclude(followers=followers).update(
                    followers=followers)
        # The account's count when the package started: the last reading in the two weeks up to
        # its first day, else the first one after it. "Now": the latest reading of that time.
        recent = [(d, f) for d, f in readings if start - timedelta(days=READING_LOOKBACK_DAYS) <= d <= end]
        before = [f for d, f in recent if d <= start]
        after = [f for d, f in recent if d > start]
        if sub.start_followers is None and (before or after):
            sub.start_followers = before[-1] if before else after[0]
        if recent:
            sub.current_followers = recent[-1][1]
        sub.projection = _projection(account.get("projection"))
        fields = ["start_followers", "current_followers", "projection", "stats_at", "updated_at"]
        if "shared_usernames" in account:      # older Linksterr builds don't send it: keep what we have
            sub.shared_usernames = _shared(account.get("shared_usernames"), sub.platform, start, end)
            fields.append("shared_usernames")
        sub.stats_at = now
        sub.save(update_fields=fields)
    return written


def sync(subs, force=False):
    """Fetch and store the numbers of these subscriptions (those that have started). At most
    one fetch per subscription every FRESH_SECONDS unless `force`. Returns how many were
    updated; never raises, so a Linksterr outage only means older numbers."""
    if not enabled():
        return 0
    subs = [s for s in subs if s.started_at and _valid(s)
            and (force or cache.add(f"linksterr-sync:{s.pk}", 1, FRESH_SECONDS))]
    if not subs:
        return 0
    today = timezone.now().astimezone(dt_timezone.utc).date()
    keys = {account_key(s) for s in subs}
    # Every package of these accounts on this site, whoever bought it, so no day is counted twice.
    periods = _periods([s for s in AgencySubscription.objects.exclude(started_at=None) if account_key(s) in keys], today)
    oldest = today - timedelta(days=MAX_DAYS - 1)
    since = max(min(_since(s, periods[s.pk][0], today) for s in subs), oldest)
    accounts = sorted({account_key(s) for s in subs})
    data = {}
    for i in range(0, len(accounts), MAX_ACCOUNTS):
        batch = accounts[i:i + MAX_ACCOUNTS]
        try:
            data.update(fetch(batch, min(since, today), today))
        except (requests.RequestException, ValueError, KeyError, TypeError):
            logger.warning("Linksterr sync failed for %s", batch, exc_info=True)
    updated = 0
    for sub in subs:
        account = data.get(account_key(sub))
        if account is None:
            continue
        start, end = periods[sub.pk]
        try:
            store(sub, account, today, start, end)
            updated += 1
        except Exception:
            logger.exception("Could not store Linksterr numbers for subscription #%s", sub.pk)
    return updated


def ping():
    """Ask Linksterr to bring the campaigns in line with the subscriptions now: it reads the list
    itself and opens, renews, pauses or ends campaigns (its cron does the same as a fallback).
    Never raises."""
    if not enabled():
        return False
    try:
        requests.post(settings.LINKSTERR_API_URL.rstrip("/") + SYNC_PATH, timeout=(3, 5),
                      headers={"Authorization": f"Bearer {settings.LINKSTERR_AGENCY_TOKEN}"}).raise_for_status()
        return True
    except requests.RequestException:
        logger.warning("Linksterr sync ping failed", exc_info=True)
        return False


def ping_soon():
    """ping() without holding up the request or the Stripe webhook that changed a subscription."""
    if enabled():
        threading.Thread(target=ping, daemon=True).start()


def _shares(value):
    """Only well-formed rows of Linksterr's audience lists: code, name, pct (0-100)."""
    rows = []
    for row in value if isinstance(value, list) else []:
        if not isinstance(row, dict):
            continue
        code, name, pct = row.get("code"), row.get("name"), row.get("pct")
        if (isinstance(code, str) and isinstance(name, str) and isinstance(pct, (int, float))
                and not isinstance(pct, bool) and 0 <= pct <= 100):
            rows.append({"code": code[:8], "name": name[:60], "pct": round(float(pct), 1)})
    return rows[:40]


def audience(force=False):
    """Who the people on Linksterr links are (owner 2026-12-19): {"since", "until", "days", "generated_at",
    "languages": [{"code", "name", "pct"}], "countries": [...]}, percentages of the last 30 days' unique human
    visitors (language = the device's preferred language). The packages are delivered to these people, so it says
    which audiences a package can reach. None if the token is unset or Linksterr cannot be read. Cached an hour."""
    if not enabled():
        return None
    data = None if force else cache.get(AUDIENCE_CACHE)
    if data is not None:
        return data
    try:
        response = requests.get(settings.LINKSTERR_API_URL.rstrip("/") + AUDIENCE_PATH, timeout=TIMEOUT,
                                headers={"Authorization": f"Bearer {settings.LINKSTERR_AGENCY_TOKEN}"})
        response.raise_for_status()
        raw = response.json()
        if not isinstance(raw, dict):
            raise ValueError("not an object")
    except (requests.RequestException, ValueError) as e:
        logger.warning(f"Linksterr audience: {e}")
        return None
    days = raw.get("days")
    data = {"since": str(raw.get("since") or "")[:10], "until": str(raw.get("until") or "")[:10],
            "days": days if isinstance(days, int) and not isinstance(days, bool) else None,
            "generated_at": str(raw.get("generated_at") or "")[:25],
            "languages": _shares(raw.get("languages")), "countries": _shares(raw.get("countries"))}
    cache.set(AUDIENCE_CACHE, data, AUDIENCE_SECONDS)
    return data
