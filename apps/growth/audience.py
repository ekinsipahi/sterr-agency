"""Where followers come from right now: the language mix of the people in our network.

To update, replace LANGUAGES with the new shares (percent, biggest first). The order form
draws its chart from it in every language. A language needs a name in each language's
UI["audience_langs"] to get its own slice; one without a name counts under "Other"."""
import math

UPDATED = "2026-12-19"
LANGUAGES = (
    ("en", 55.9), ("es", 8.8), ("pt", 5.9), ("id", 5.1), ("ru", 4.7), ("fr", 3.1), ("ar", 2.6), ("tr", 2.4),
    ("vi", 1.4), ("de", 1.2), ("uk", 0.9), ("th", 0.9), ("zh", 0.9), ("it", 0.8), ("pl", 0.7),
)
SHOWN = 8   # slices with their own colour; the rest is "Other"

# Eight hues that stay apart for colour-blind readers on the dark form card (checked as a set).
# A language keeps its colour while it stays in the chart; a newcomer takes the one that was freed.
PALETTE = ("#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263")
COLOR_OF = dict(zip(("en", "es", "pt", "id", "ru", "fr", "ar", "tr"), PALETTE))
OTHER_COLOR = "#8a867d"
GAP = 0.7   # percent of the ring left empty between two slices


def _shown(names):
    return [(code, share) for code, share in LANGUAGES if code in names][:SHOWN]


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
    hidden = [share for code, share in LANGUAGES if code not in shown]
    return pct.format(pct=math.ceil(max(hidden))) if hidden else ""
