"""The website + customer acquisition offer (user decision, 2026-12-16): we build the website start to
finish, bring visitors every month, set up a CRM, and refund the client if it brings no customers.
Four pages per language, written by hand (not generated per city or keyword):

    main   the offer itself (small business website design / web sitesi yaptırmak)
    leads  lead generation website + client acquisition system + CRM
    cost   website design cost / web sitesi fiyatları
    ai     AI website builder or a team that brings customers

    apps/intl/offers/<code>.py   DATA = {"ui": {...}, "pages": {key: {...}}}

Turkish lives at the site root, English under /en/. {price} is the lowest monthly plan:
English from apps.intl.pricing (USD), Turkish from the admin's packages (TL).
"""
import json
import re
from importlib import import_module

from apps.core.languages import DEFAULT

OFFER_LANGS = ("en", "tr")
PAGE_KEYS = ("main", "leads", "cost", "ai")
PAGE_FIELDS = ("slug", "nav", "title", "description", "h1", "lede", "keywords", "body", "faqs")
TITLE_MAX, DESCRIPTION_MAX = 68, 165

OFFERS = {code: import_module(f"apps.intl.offers.{code}").DATA for code in OFFER_LANGS}


def path(code, key):
    prefix = "" if code == "tr" else f"/{code}"
    return f"{prefix}/{OFFERS[code]['pages'][key]['slug']}/"


def routes():
    """(path without leading slash, lang, key) for every offer page."""
    return [(path(code, key)[1:], code, key) for code in OFFER_LANGS for key in PAGE_KEYS]


def lang_links(key):
    from apps.core.languages import LANG_BY_CODE
    return [(LANG_BY_CODE[code], path(code, key)) for code in OFFER_LANGS]


def alternates(key):
    return [(code, path(code, key)) for code in OFFER_LANGS] + [("x-default", path(DEFAULT, key))]


def lowest_price(code):
    """The lowest monthly plan as this language shows it."""
    if code == "tr":
        from apps.core.models import Package
        low = Package.objects.filter(is_active=True).order_by("price").values_list("price", flat=True).first()
        return f"{low:,}".replace(",", ".") + " ₺" if low else "50.000 ₺"   # the /paketler/ starting price
    from apps.intl.pricing import price_for
    return price_for(code)["display"]


def fill(value, price):
    if isinstance(value, str):
        return value.replace("{price}", price)
    if isinstance(value, (list, tuple)):
        return type(value)(fill(v, price) for v in value)
    if isinstance(value, dict):
        return {k: fill(v, price) for k, v in value.items()}
    return value


def page(code, key, price):
    """(ui, page) with {price} filled in."""
    return fill(OFFERS[code]["ui"], price), fill(OFFERS[code]["pages"][key], price)


# Never on the site (no-SEO rule), and nothing that names the delivery network.
FORBIDDEN = re.compile(r"\bSEO\b|arama motoru|search engine|linksterr|garanti|guarantee|\bfree\b|ücretsiz|bedava", re.I)


def check(code, price="$749"):
    """Problems in a language's offer copy (empty when clean)."""
    problems = []
    data = OFFERS[code]
    if set(data["pages"]) != set(PAGE_KEYS):
        problems.append(f"{code}: pages must be {PAGE_KEYS}")
    slugs = [p["slug"] for p in data["pages"].values()]
    if len(set(slugs)) != len(slugs) or any(not re.fullmatch(r"[a-z0-9-]+", s) for s in slugs):
        problems.append(f"{code}: slugs must be unique, lowercase ASCII and hyphens")
    if FORBIDDEN.search(json.dumps(data["ui"], ensure_ascii=False)):
        problems.append(f"{code} ui: forbidden word {FORBIDDEN.search(json.dumps(data['ui'], ensure_ascii=False)).group(0)!r}")
    for key in PAGE_KEYS:
        p = fill(data["pages"].get(key, {}), price)
        where = f"{code}/{key}"
        if set(p) != set(PAGE_FIELDS):
            problems.append(f"{where}: fields must be {PAGE_FIELDS}")
            continue
        if len(p["title"]) > TITLE_MAX:
            problems.append(f"{where}: title {len(p['title'])} > {TITLE_MAX}")
        if len(p["description"]) > DESCRIPTION_MAX:
            problems.append(f"{where}: description {len(p['description'])} > {DESCRIPTION_MAX}")
        text = json.dumps({k: v for k, v in p.items() if k != "keywords"}, ensure_ascii=False).lower().replace("i̇", "i")
        if FORBIDDEN.search(text):
            problems.append(f"{where}: forbidden word {FORBIDDEN.search(text).group(0)!r}")
        for kw in p["keywords"]:
            if kw.lower() not in text:
                problems.append(f"{where}: keyword not used: {kw!r}")
        if len(p["faqs"]) < 3:
            problems.append(f"{where}: at least 3 FAQs")
    return problems
