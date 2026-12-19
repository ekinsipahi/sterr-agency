from django import template

from apps.growth import audience

register = template.Library()


@register.inclusion_tag("growth/_audience.html")
def audience_chart(gu):
    """The red notice and the chart of where followers come from. Nothing for a platform
    whose wording leaves the notice empty (YouTube)."""
    if not gu.get("country_notice"):
        return {"rows": []}
    names, pct = gu["audience_langs"], gu["audience_pct"].replace(" ", "\u00a0")   # "56 %" never breaks in two
    rows = audience.slices(names, gu["audience_other"], pct)
    return {"rows": rows, "gu": gu, "top": rows[0],
            "note": gu["audience_note"].replace("{max}", audience.biggest_hidden(names, pct))}
