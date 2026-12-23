"""The website + customer acquisition offer (user decision, 2026-12-16): we build the website start to
finish, bring visitors every month, set up a CRM, and refund the client if it brings no customers.
Written by hand (not generated per city or keyword):

    main   the offer itself (small business website design / web sitesi yaptırmak), with the lead generation
           website, the client acquisition system and the CRM
    leads  the same offer from the lead generation side; out of Google since 2026-12-22 (apps/core/google.py),
           its text and keywords are on main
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
PAGE_KEYS = ("main", "leads", "cost", "ai")           # in every offer language
EXTRA_KEYS = {"en": ("trades",)}                       # pages of one language only (UK plumbers & electricians, £599)
PAGE_FIELDS = ("slug", "nav", "title", "description", "h1", "lede", "keywords", "body", "faqs")
OPTIONAL_FIELDS = ("plan", "refund", "refund_text")   # a single plan instead of the three tiers; its own promise
TITLE_MAX, DESCRIPTION_MAX = 68, 165

OFFERS = {code: import_module(f"apps.intl.offers.{code}").DATA for code in OFFER_LANGS}

# "Google & AI visibility", shown right above the plans (user decision, 2026-12-19). Never the word SEO.
AI = {
    "en": {
        "eyebrow": "Google & AI visibility",
        "title": ("Found on Google Maps. ", "Recommended by AI."),
        "text": "People don't only search any more: they ask ChatGPT, Google's AI and Maps for a business they can trust. Every plan makes your business easy to find there, and easy to recommend.",
        "points": (
            ("Google Maps", "A complete Business Profile with photos, services and reviews that match your website."),
            ("AI answers", "Clear pages on what you do and where, so assistants like ChatGPT and Google's AI can understand you and suggest you."),
            ("Reviews", "A simple way to ask happy customers for a review, so your proof keeps growing."),
            ("One identity everywhere", "The same name, address and phone on every listing, so Google and AI tools are sure it's you."),
        ),
        "links_title": "It starts with the website",
        "links": (("main", "Small business website design"), ("cost", "What website design costs in 2026"),
                  ("ai", "An AI website builder or an agency?"), ("trades", "Websites for plumbers and electricians")),
    },
    "tr": {
        "eyebrow": "Google ve yapay zeka görünürlüğü",
        "title": ("Google Haritalar'da bulunun. ", "Yapay zeka sizi önersin."),
        "text": "İnsanlar artık sadece arama yapmıyor; güvenebilecekleri bir işletmeyi ChatGPT'ye, Google'ın yapay zekasına ve Haritalar'a soruyor. Her pakette işletmenizi orada kolay bulunan ve kolay önerilen hale getiriyoruz.",
        "points": (
            ("Google Haritalar", "Fotoğrafları, hizmetleri ve sitenizle uyumlu yorumlarıyla eksiksiz bir işletme profili."),
            ("Yapay zeka cevapları", "Ne yaptığınızı ve nerede olduğunuzu anlatan net sayfalar; ChatGPT ve Google'ın yapay zekası sizi anlayıp önerebilsin."),
            ("Yorumlar", "Memnun müşterilerden kolayca yorum istemenin bir yolu; kanıtınız sürekli büyür."),
            ("Her yerde aynı kimlik", "Her listede aynı ad, adres ve telefon; Google ve yapay zeka araçları sizden emin olsun."),
        ),
    },
}


def keys(code):
    return PAGE_KEYS + EXTRA_KEYS.get(code, ())


def langs_with(key):
    return [code for code in OFFER_LANGS if key in keys(code)]


def path(code, key):
    prefix = "" if code == "tr" else f"/{code}"
    return f"{prefix}/{OFFERS[code]['pages'][key]['slug']}/"


def routes():
    """(path without leading slash, lang, key) for every offer page."""
    return [(path(code, key)[1:], code, key) for code in OFFER_LANGS for key in keys(code)]


def lang_links(key):
    from apps.core.languages import LANG_BY_CODE
    return [(LANG_BY_CODE[code], path(code, key)) for code in langs_with(key)]


def alternates(key):
    langs = langs_with(key)
    return [(code, path(code, key)) for code in langs] + ([("x-default", path(DEFAULT, key))] if DEFAULT in langs else [])


def lowest_price(code):
    """The lowest monthly plan as this language shows it."""
    if code == "tr":
        from apps.core.models import Package
        low = Package.objects.filter(is_active=True).order_by("price").values_list("price", flat=True).first()
        return f"{low:,}".replace(",", ".") + " ₺" if low else "38.499 ₺"   # the /paketler/ starting price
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
    if set(data["pages"]) != set(keys(code)):
        problems.append(f"{code}: pages must be {keys(code)}")
    slugs = [p["slug"] for p in data["pages"].values()]
    if len(set(slugs)) != len(slugs) or any(not re.fullmatch(r"[a-z0-9-]+", s) for s in slugs):
        problems.append(f"{code}: slugs must be unique, lowercase ASCII and hyphens")
    if FORBIDDEN.search(json.dumps(data["ui"], ensure_ascii=False)):
        problems.append(f"{code} ui: forbidden word {FORBIDDEN.search(json.dumps(data['ui'], ensure_ascii=False)).group(0)!r}")
    for key in keys(code):
        p = fill(data["pages"].get(key, {}), price)
        where = f"{code}/{key}"
        if not set(PAGE_FIELDS) <= set(p) <= set(PAGE_FIELDS) | set(OPTIONAL_FIELDS):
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
