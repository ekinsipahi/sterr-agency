"""Checks a language's growth copy against the English source: same keys and shapes,
meta lengths, wording rules, and that every keyword assigned to a page appears on it.
Body sections, FAQ counts and keyword lists are each language's own: English carries
sections and questions for English-only searches that the other languages don't have.
Used by the tests and by `manage.py check_growth_copy <code>` (which only imports the
files of the languages it checks, so a half-written translation elsewhere can't break it)."""
import json
import re
from importlib import import_module

from .constants import CREATOR_PAGES, PLATFORMS, has_language, pages_for

TITLE_MAX, DESCRIPTION_MAX = 68, 165
# Never on the site: search-engine talk, promises we can't make, competitor brands,
# selling accounts or engagement, and made-up reviews.
FORBIDDEN = re.compile(r"\bSEO\b|guarantee|garanti|garan[țt]|gwaranc|гарант|zəmanət|ضمان|bedava|ücretsiz|buzzoid|passthevote|stormlikes|goread|socialwick|superviral|famety|"
                       r"bulkoid|megafamous|useviral|media ?mister|smm panel|\bfree\b|gratis|gratuit|"
                       r"\bpaypal\b|crypto|bitcoin|5[- ]star|★", re.I)

# Prices and delivery windows of the one-time packages the monthly agency package replaced.
STALE = re.compile(r"34[.,]99|59[.,]99|124[.,]99|229[.,]99|\b(?:7|14|24|30|60)[–-](?:14|24|36|60|120)\b")


# Our network shows the profile to its visitors and asks them to follow, like and comment; each one decides
# (owner, 2026-12-23). So no page says that people find the profile by themselves or act unprompted.
UNPROMPTED = {code: re.compile(pattern, re.I) for code, pattern in {
    "en": r"all on their own|(?:discover|discovering|find|finds) your (?:profile|channel)",
    "tr": r"kendi iste(?:ği|kleri)yle|kendiliğinden (?:beğen|izle|takip|yorum)|profilinizi (?:her gün )?(?:keşfe|bulur|bulup)",
    "ar": r"من تلقاء أنفسهم|يكتشف أشخاص|اكتشاف ملفك|يجدون ملفك",
    "az": r"öz istə(?:yi|kləri) ilə|profilinizi (?:kəşf|tap)",
    "da": r"helt af sig selv|(?:opdager|opdage|finder) (?:din|jeres) profil",
    "de": r"ganz von selbst|(?:entdecken|finden) (?:jeden Tag |weiter )?Ihr Profil",
    "es": r"por su cuenta|(?:descubren|descubriendo|encuentran) tu perfil",
    "fr": r"d['’](?:eux|elles)-mêmes|(?:découvrent|découvrir|trouvent) votre profil",
    "it": r"di loro iniziativa|(?:scoprono|scoprire|trovano) il tuo profilo",
    "nl": r"uit zichzelf|(?:ontdekken|vinden) (?:elke dag )?uw profiel|uw profiel ontdekken",
    "no": r"helt av seg selv|(?:oppdager|oppdage|finner) profilen din",
    "pl": r"z własnej (?:woli|inicjatywy)|z ich własnej|(?:odkrywają|znajdują) Twój profil",
    "ro": r"din proprie inițiativă|îți (?:descoperă|descopere|găsesc) profilul",
    "ru": r"по собственному желанию|сами по себе|(?:находят|находить|открывают для себя) ваш профиль",
    "sv": r"av egen vilja|(?:hittar|hitta|upptäcker) din profil",
    "uk": r"з власної (?:волі|ініціативи)|(?:знаходять|знаходити|відкривають для себе) ваш профіль",
}.items()}

# A page of one platform must not talk about the others (each has its own section).
OTHER_PLATFORMS = {"instagram": ("tiktok",), "tiktok": ("instagram",), "youtube": ("instagram", "tiktok")}


def sections(code):
    """The platforms that have pages in this language, plus the creators hub."""
    return tuple(p for p in PLATFORMS if has_language(p, code)) + ("creators",)


def load(code):
    """(UI, {platform: its UI overrides}, {section: DATA}) of a language."""
    module = import_module(f"apps.growth.i18n.{code}")
    extras = {p: getattr(module, p.upper()) for p in PLATFORMS if getattr(module, p.upper(), None)}
    pages = {p: import_module(f"apps.growth.pages.{p}.{code}").DATA for p in sections(code)}
    return module.UI, extras, pages


def shape(value, skip=("body", "faqs", "keywords", "geo", "subs")):
    if isinstance(value, dict):
        return {k: shape(v, skip) for k, v in value.items() if k not in skip}
    if isinstance(value, (list, tuple)):
        return [shape(v, skip) for v in value]
    return type(value).__name__


def fold(text):
    """Lowercase for keyword matching; Turkish "İ" lowercases to "i" + a combining dot, drop the dot."""
    return text.lower().replace("i\u0307", "i")


def page_text(page):
    return fold(json.dumps({k: v for k, v in page.items() if k != "minutes"}, ensure_ascii=False))


def check(code):
    """List of problems (empty when the language is complete and clean)."""
    problems = []
    ref_ui, _, ref_pages = load("en")
    try:
        ui, extras, pages = load(code)
    except Exception as exc:  # noqa: BLE001 - report import/syntax errors as a problem
        return [f"{code}: cannot import: {exc!r}"]

    if set(ui) != set(ref_ui):
        problems.append(f"{code} UI keys: missing {sorted(set(ref_ui) - set(ui))}, extra {sorted(set(ui) - set(ref_ui))}")
    for key, value in ref_ui.items():
        if key in ui and shape(ui[key]) != shape(value):
            problems.append(f"{code} UI[{key!r}] shape differs from English")
        pairs = [(value, ui.get(key))] if isinstance(value, str) else (
            list(zip(value, ui[key])) if isinstance(value, (list, tuple)) and key in ui else [])
        for ref_text, text in pairs:
            for ph in re.findall(r"\{[a-z_]+\}", ref_text) if isinstance(ref_text, str) else []:
                if text is not None and ph not in text:
                    problems.append(f"{code} UI[{key!r}] lost placeholder {ph}")
    # A platform's own wording replaces general strings: same shape and placeholders as what it replaces.
    for platform, extra in extras.items():
        if not has_language(platform, code):
            problems.append(f"{code}: {platform.upper()} wording for a platform this language has no pages for")
        for key, value in extra.items():
            if key in ref_ui and shape(value) != shape(ref_ui[key]):
                problems.append(f"{code} {platform.upper()}[{key!r}] shape differs from UI[{key!r}]")
            for ph in re.findall(r"\{[a-z_]+\}", ref_ui[key]) if isinstance(ref_ui.get(key), str) else []:
                if ph != "{platform}" and ph not in value:
                    problems.append(f"{code} {platform.upper()}[{key!r}] lost placeholder {ph}")
    everything = json.dumps([ui, extras, pages], ensure_ascii=False)
    for stale in STALE.findall(everything):
        problems.append(f"{code}: left over from the one-time packages: {stale!r}")
    for claim in sorted({m.group(0) for m in UNPROMPTED[code].finditer(everything)}):
        problems.append(f"{code}: says people act unprompted ({claim!r}); we show the profile and ask, they decide")
    if FORBIDDEN.search(json.dumps([ui, extras], ensure_ascii=False)):
        problems.append(f"{code} UI: forbidden word {FORBIDDEN.search(json.dumps([ui, extras], ensure_ascii=False)).group(0)!r}")

    for platform in sections(code):
        data, ref = pages[platform], ref_pages[platform]
        page_keys = CREATOR_PAGES if platform == "creators" else pages_for(platform)
        where = f"{code}/{platform}"
        if shape(data) != shape(ref):
            problems.append(f"{where}: page structure differs from English (keys, tuple sizes, list lengths)")
        if set(data.get("subs", {})) != set(page_keys) - {"main"}:
            problems.append(f"{where}: subs must cover {sorted(set(page_keys) - {'main'})}")
        slugs = list(data.get("subs", {}).values())
        if len(set(slugs)) != len(slugs) or not re.fullmatch(r"[a-z0-9-]+", data.get("base", "")) or any(
                not re.fullmatch(r"[a-z0-9-]+|(/[a-z0-9-]+)+/", s) for s in slugs):
            problems.append(f"{where}: slugs must be unique, lowercase ASCII and hyphens (or /a-path/ for pages of their own)")
        titles = set()
        for page in page_keys:
            p = data.get(page)
            if not p:
                continue
            for field in ("body", "faqs"):
                if field in ref[page] and not p.get(field):
                    problems.append(f"{where}/{page}: empty {field}")
            if any(not (isinstance(qa, (list, tuple)) and len(qa) == 2 and all(isinstance(x, str) and x.strip() for x in qa))
                   for qa in p.get("faqs", [])):
                problems.append(f"{where}/{page}: every FAQ must be a (question, answer) pair")
            if len(p["title"]) > TITLE_MAX:
                problems.append(f"{where}/{page}: title {len(p['title'])} > {TITLE_MAX}: {p['title']}")
            if len(p["description"]) > DESCRIPTION_MAX:
                problems.append(f"{where}/{page}: description {len(p['description'])} > {DESCRIPTION_MAX}")
            titles.add(p["title"])
            text = page_text(p)
            if "{platform}" in text:
                problems.append(f"{where}/{page}: '{{platform}}' placeholder in page copy (write the name out)")
            m = FORBIDDEN.search(text)
            if m:
                problems.append(f"{where}/{page}: forbidden word {m.group(0)!r}")
            for other in OTHER_PLATFORMS.get(platform, ()):
                if other in text:
                    problems.append(f"{where}/{page}: mentions {other}")
            for kw in data.get("keywords", {}).get(page, []):
                if fold(kw) not in text:
                    problems.append(f"{where}/{page}: keyword not used: {kw!r}")
        for key, g in data.get("geo", {}).items():
            if len(g["title"]) > TITLE_MAX or len(g["description"]) > DESCRIPTION_MAX:
                problems.append(f"{where}/geo:{key}: title or description too long")
            if FORBIDDEN.search(page_text(g)):
                problems.append(f"{where}/geo:{key}: forbidden word {FORBIDDEN.search(page_text(g)).group(0)!r}")
        if len(titles) != len(page_keys):
            problems.append(f"{where}: page titles must be unique")
        if set(data.get("keywords", {})) != set(page_keys):
            problems.append(f"{where}: keywords must list every page")
    return problems


# Promotion pages (apps/growth/promo.py): our network is "our own network", never its site or brand.
PROMO_FORBIDDEN = re.compile(r"linksterr|link ?shortener|kostenlos|darmowy|darmowa|gratuito|gratuita|gratuit|bezpłatn", re.I)


def check_promo(code):
    """Problems of a language's promotion pages (empty when complete and clean)."""
    from . import promo

    problems = []
    try:
        data = import_module(f"apps.growth.pages.promo.{code}").DATA
        ref = import_module("apps.growth.pages.promo.en").DATA
    except Exception as exc:  # noqa: BLE001 - report import/syntax errors as a problem
        return [f"{code}: cannot import promo: {exc!r}"]
    numbers = promo.network(code)
    ui, ref_ui = data.get("ui", {}), ref["ui"]
    if set(ui) != set(promo.UI_KEYS):
        problems.append(f"{code} promo ui keys: missing {sorted(set(promo.UI_KEYS) - set(ui))}, extra {sorted(set(ui) - set(promo.UI_KEYS))}")
    for key, value in ref_ui.items():
        if key in ui and shape(ui[key]) != shape(value):
            problems.append(f"{code} promo ui[{key!r}] shape differs from English")
        for ph in re.findall(r"\{[a-z_]+\}", json.dumps(value)):
            if key in ui and ph not in json.dumps(ui[key], ensure_ascii=False):
                problems.append(f"{code} promo ui[{key!r}] lost placeholder {ph}")
    ui_text = json.dumps(ui, ensure_ascii=False)
    for rule in (FORBIDDEN, PROMO_FORBIDDEN, UNPROMPTED[code]):
        if rule.search(ui_text):
            problems.append(f"{code} promo ui: forbidden word {rule.search(ui_text).group(0)!r}")
    for platform in ("instagram", "tiktok"):
        if platform in ui_text.lower():
            problems.append(f"{code} promo ui: names {platform} (the ui is shared by both platforms)")
    slugs = []
    for platform in promo.PROMO_PLATFORMS:
        p = data.get(platform)
        where = f"{code}/promo/{platform}"
        if p is None:
            continue
        if set(p) != set(promo.PAGE_KEYS):
            problems.append(f"{where}: keys must be {sorted(promo.PAGE_KEYS)}")
            continue
        if shape(p, skip=("body", "faqs", "keywords", "compare_rows")) != shape(ref[platform], skip=("body", "faqs", "keywords", "compare_rows")):
            problems.append(f"{where}: page structure differs from English")
        if not re.fullmatch(r"[a-z0-9-]+", p["slug"]):
            problems.append(f"{where}: slug must be lowercase ASCII and hyphens")
        slugs.append(p["slug"])
        if any(len(row) != 3 for row in p["compare_rows"]) or len(p["compare_rows"]) < 4:
            problems.append(f"{where}: compare_rows must be 4+ (label, ads, ours) rows")
        if len(p["faqs"]) < 4 or any(len(qa) != 2 for qa in p["faqs"]):
            problems.append(f"{where}: 4+ FAQs, each a (question, answer) pair")
        filled = promo.fill(p, numbers)
        if len(filled["title"]) > TITLE_MAX:
            problems.append(f"{where}: title {len(filled['title'])} > {TITLE_MAX}: {filled['title']}")
        if len(filled["description"]) > DESCRIPTION_MAX:
            problems.append(f"{where}: description {len(filled['description'])} > {DESCRIPTION_MAX}")
        text = page_text(filled)
        for rule in (FORBIDDEN, STALE, PROMO_FORBIDDEN, UNPROMPTED[code]):
            if rule.search(text):
                problems.append(f"{where}: forbidden word {rule.search(text).group(0)!r}")
        if re.search(r"\{[a-z_]+\}", text):
            problems.append(f"{where}: unfilled placeholder {re.search(r'{[a-z_]+}', text).group(0)}")
        for other in OTHER_PLATFORMS[platform]:
            if other in text:
                problems.append(f"{where}: mentions {other}")
        for kw in p["keywords"]:
            if fold(kw) not in page_text({k: v for k, v in filled.items() if k != "keywords"}):
                problems.append(f"{where}: keyword not used: {kw!r}")
    if len(set(slugs)) != len(slugs):
        problems.append(f"{code} promo: slugs must be unique")
    return problems
