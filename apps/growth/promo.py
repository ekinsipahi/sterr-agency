"""Promotion pages: "advertise on Instagram / TikTok" money pages, one per language and platform.
Each one is an organic page and a Google Ads landing page in its language, with the influencer
packages and the order form of the follower pages (views.order with page "promo").

    apps/growth/pages/promo/<code>.py   DATA = {
        "index": True,       # False: an ad-only language (noindex, left out of the sitemap)
        "ui": {...},          # this language's section titles and shared blocks (keys: UI_KEYS)
        "instagram": {...},   # one page per platform (keys: PAGE_KEYS)
        "tiktok": {...},
    }

A language goes live by adding its file, a platform by adding its page to that file. In the
copy, {people}, {countries} and {as_of} are filled from NETWORK: our own network, real
numbers only. Never name the network's site or brand on these pages.
"""
from datetime import date
from importlib import import_module

from django.utils import formats, translation

from apps.core.languages import DEFAULT, LANGS

from . import plan

PROMO_PLATFORMS = ("instagram", "tiktok")

# Visitors of our own network in the last full month (GA4 active users and countries).
# Nov 2026: 15,579 people from 181 countries. Round down; update when the real figure changes.
NETWORK = {"people": 15000, "countries": 180, "as_of": date(2026, 11, 30)}
TRUSTPILOT_URL = "https://www.trustpilot.com/review/sterragency.com"

CAPITAL_MONTHS = ("en", "de", "tr")   # languages that capitalize month names

PAGE_KEYS = ("slug", "nav", "title", "description", "h1", "lede", "keywords", "compare_rows", "body", "faqs")
UI_KEYS = ("eyebrow", "cta", "compare_link", "network_eyebrow", "network_title", "network_text", "network_people",
           "network_countries", "network_note", "compare_title", "compare_cols", "steps_title", "steps",
           "who_title", "who_text", "who_rows", "trustpilot", "updated", "also_title", "also_growth", "also_other")

PROMO = {}
for _lang in LANGS:
    try:
        PROMO[_lang.code] = import_module(f"apps.growth.pages.promo.{_lang.code}").DATA
    except ModuleNotFoundError:
        pass


def has(code, platform):
    return platform in PROMO_PLATFORMS and platform in PROMO.get(code, {})


def path(code, platform):
    prefix = "" if code == "tr" else f"/{code}"
    return f"{prefix}/{PROMO[code][platform]['slug']}/"


def indexed(code):
    return PROMO[code].get("index", True)


def routes():
    """(path without leading slash, lang, platform) for every promotion page."""
    return [(path(code, p)[1:], code, p) for code in PROMO for p in PROMO_PLATFORMS if has(code, p)]


def lang_links(platform):
    """Language menu rows (Lang, url): the languages that have this platform's promotion page."""
    return [(lang, path(lang.code, platform)) for lang in LANGS if has(lang.code, platform)]


def alternates(platform):
    """hreflang set among the indexed languages."""
    alts = [(lang.code, url) for lang, url in lang_links(platform) if indexed(lang.code)]
    if has(DEFAULT, platform) and indexed(DEFAULT):
        alts.append(("x-default", path(DEFAULT, platform)))
    return alts


def network(code):
    """The NETWORK numbers as this language writes them."""
    with translation.override("nb" if code == "no" else code):
        as_of = formats.date_format(NETWORK["as_of"], "F Y")
    if code not in CAPITAL_MONTHS:  # "novembre 2026", not "Novembre 2026", mid-sentence
        as_of = as_of[:1].lower() + as_of[1:]
    return {"people": plan.count(NETWORK["people"], code), "countries": plan.count(NETWORK["countries"], code), "as_of": as_of}


def fill(value, numbers):
    """{people}, {countries}, {as_of} filled in, through strings, lists and tuples."""
    if isinstance(value, str):
        for name, number in numbers.items():
            value = value.replace("{" + name + "}", number)
        return value
    if isinstance(value, (list, tuple)):
        return type(value)(fill(v, numbers) for v in value)
    if isinstance(value, dict):
        return {k: fill(v, numbers) for k, v in value.items()}
    return value


def page(code, platform):
    """(ui, page) of a promotion page with the network numbers filled in."""
    numbers = network(code)
    return fill(PROMO[code]["ui"], numbers), fill(PROMO[code][platform], numbers)


def menu_items(code):
    """[(label, url)] of this language's promotion pages, for the navbar."""
    return [(PROMO[code][p]["nav"], path(code, p)) for p in PROMO_PLATFORMS if has(code, p)]
