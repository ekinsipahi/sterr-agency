"""Where followers come from right now: the language mix of the people in our network.

The shares come from Linksterr (the last 30 days, apps/growth/linksterr.py::audience). A page never
waits for it: it shows the last numbers we got and asks for new ones in the background once they are
an hour old. Until the first answer arrives, or if Linksterr cannot be read, it shows SNAPSHOT.
A language needs a name in each language's UI["audience_langs"] to get its own slice; one without
a name counts under "Other"."""
import math
import threading
import time

from django.core.cache import cache

from . import linksterr

# What Linksterr reported on 2026-12-19 (percent, biggest first): shown until live numbers arrive.
SNAPSHOT = (
    ("en", 55.9), ("es", 8.8), ("pt", 5.9), ("id", 5.1), ("ru", 4.7), ("fr", 3.1), ("ar", 2.6), ("tr", 2.4),
    ("vi", 1.4), ("de", 1.2), ("uk", 0.9), ("th", 0.9), ("zh", 0.9), ("it", 0.8), ("pl", 0.7),
)
KEPT, KEEP_SECONDS = "audience-languages", 30 * 24 * 3600   # the last good answer outlives a Linksterr outage
FRESH_SECONDS = 3600                                         # ask again once it is this old
RETRY_SECONDS = 600                                          # one request at a time, and no hammering when it fails
SHOWN = 8   # slices with their own colour; the rest is "Other"

# Eight hues that stay apart for colour-blind readers on the dark form card (checked as a set).
# A language keeps its colour while it stays in the chart; a newcomer takes the one that was freed.
PALETTE = ("#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263")
COLOR_OF = dict(zip(("en", "es", "pt", "id", "ru", "fr", "ar", "tr"), PALETTE))
OTHER_COLOR = "#8a867d"
GAP = 0.7   # percent of the ring left empty between two slices


def _live(data):
    """Linksterr's language rows as ((code, share), ...), biggest first; None when they don't look like a
    real mix (too few languages, or shares that don't add up to a whole)."""
    merged = {}
    for row in (data or {}).get("languages") or []:
        code = row["code"].split("-")[0].lower()       # "pt-BR" counts as Portuguese
        if code and code != "other" and row["pct"] > 0:
            merged[code] = round(merged.get(code, 0) + row["pct"], 1)
    rows = tuple(sorted(merged.items(), key=lambda item: -item[1]))
    return rows if len(rows) >= 3 and 50 <= sum(share for _, share in rows) <= 100.5 else None


def refresh():
    """Fetch the mix from Linksterr and keep it. Runs in a background thread."""
    rows = _live(linksterr.audience(force=True))
    if rows:
        cache.set(KEPT, {"rows": rows, "at": time.time()}, KEEP_SECONDS)
    return rows


def shares():
    """((code, share), ...) to draw now. Never waits for Linksterr."""
    kept = cache.get(KEPT)
    if ((kept is None or time.time() - kept["at"] > FRESH_SECONDS) and linksterr.enabled()
            and cache.add(KEPT + "-asking", 1, RETRY_SECONDS)):
        threading.Thread(target=refresh, daemon=True).start()
    return kept["rows"] if kept else SNAPSHOT


def _shown(names):
    return [(code, share) for code, share in shares() if code in names][:SHOWN]


def slices(names, other, pct="{pct}%"):
    """The chart's slices, biggest first, "Other" last: name, share, the label "56%",
    the colour and where the slice sits on a ring whose length is 100."""
    shown = _shown(names)
    free = [c for c in PALETTE if c not in {COLOR_OF.get(code) for code, _ in shown}]
    rows = [{"name": names[code], "share": share, "color": COLOR_OF.get(code) or free.pop(0),
             "label": pct.format(pct=round(share))} for code, share in shown]
    rest = round(100 - sum(share for _, share in shown), 1)
    if rest > 0:
        # Whole percents add up to 100: "Other" takes what the rounded slices leave.
        rows.append({"name": other, "share": rest, "color": OTHER_COLOR,
                     "label": pct.format(pct=max(1, 100 - sum(round(share) for _, share in shown)))})
    start = 0.0
    for row in rows:
        length = max(row["share"] - GAP, 0.3)
        row["dash"], row["offset"] = f"{length:.2f} {100 - length:.2f}", f"{-start:.2f}"
        start += row["share"]
    return rows


def biggest_hidden(names, pct="{pct}%"):
    """"2%": no language outside the chart reaches it. Empty when every language is shown."""
    shown = {code for code, _ in _shown(names)}
    hidden = [share for code, share in shares() if code not in shown]
    return pct.format(pct=math.ceil(max(hidden))) if hidden else ""
