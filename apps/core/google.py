"""Which pages Google gets.

Since 2026-12-24 (the owner: "hepsini geri al"): every page, in every language. Search Console showed that Google
kept showing many of the pages closed two days earlier and that they had brought most of the clicks (the week
before the first drop, 106 of 133). CLOSING below is therefore off: no page sends a googlebot noindex, the regular
sitemaps and the hreflang sets are complete again, and links go to the pages themselves.

The rule of 2026-12-22 is kept underneath and comes back with CLOSING = True (one full page per question, English
and Turkish only). What it kept out of Google:
- every page of the 14 other languages (/<code>/...): the follower, promotion and creators pages;
- the Turkish city pages (4 services x 81 provinces) and the list of provinces; the four service pages stay
  and now carry what the city pages said (apps/seo/hubs.py);
- the follower pack pages (1k, 2k, 3k, 5k, 10k) and the country pages (usa, uk, australia, europe, uae): their
  searches are answered on the platform's main page;
- pages whose subject has moved into a fuller page (MERGED and the *_MERGED lists below), with their text and
  their keywords; the six industry pages are now sections of the industries page;
- portfolio pages with no story yet: they repeat their card on /calismalarimiz/. One opens by itself as soon as
  the problem, the work or the result is written in the admin.

They stay on the site and keep selling to visitors from ChatGPT, Bing and direct links (two of the four sales
up to 2026-12-22 came to such pages from ChatGPT). Only Googlebot is told: <meta name="googlebot"
content="noindex"> (templates/partials/meta.html) and "X-Robots-Tag: googlebot: noindex"
(GoogleClosedMiddleware). They leave the regular sitemaps and the hreflang sets; a sitemap of their own
(views.REMOVED_SECTION) stays: Google sees the noindex sooner, and Bing and ChatGPT find the pages there.
A page Google gets links only to such pages in its lists; the main follower pages also link to the packs and
the countries, so Bing and ChatGPT keep finding them."""
import re
from functools import lru_cache

from .languages import INTL_CODES

# False: Google gets every page (owner, 2026-12-24). True: the rule of 2026-12-22 described above applies again.
CLOSING = False
# The day the pages were reopened: their <lastmod> in the sitemaps, so that Google comes back and sees the noindex gone.
REOPENED_ON = "2026-12-24"

OPEN_LANGS = ("en", "tr")
_CLOSED_LANG = re.compile(r"^/(?:%s)/" % "|".join(code for code in INTL_CODES if code not in OPEN_LANGS))

# Follower pages kept out of Google -> the page of the same platform that answers their searches now. Chosen with
# Search Console (2026-10-01 to 12-21): pages that sold or got clicks stay, and where two pages were shown for the
# same searches the one Google preferred stays: TikTok views: views_reels, 11 clicks, not the views page with 1;
# Instagram likes: the guide, 1,863 impressions at best around place 16, not the packages page with 33 (the guide now
# carries the packages page's text and prices); Instagram views: views_reels, 5 clicks against 2. Exception: likes_monthly
# had 2 checkouts from Google but no sale; the likes guide carries its searches.
MERGED = {
    ("en", "instagram"): {
        "non_drop": "real", "guide_speed": "likes_gradual", "instant": "likes_gradual", "likes": "blog_choose_likes",
        "likes_monthly": "blog_choose_likes", "likes_reels": "blog_choose_likes", "blog_still_buy": "blog_choose_likes",
        "views": "views_reels", "views_story": "views_reels", "blog_more_views": "views_reels", "comments_custom": "comments",
        "blog_comment_limit": "comments", "legit": "guide_buy",
    },
    ("en", "tiktok"): {
        "non_drop": "real", "guide_speed": "main", "instant": "main", "legit": "guide_buy", "likes_monthly": "likes",
        "likes_gradual": "likes", "likes_reels": "likes", "views": "views_reels", "views_story": "views_reels",
        "comments_custom": "comments", "blog_choose_likes": "likes", "blog_still_buy": "likes", "blog_comment_limit": "comments",
    },
    ("en", "youtube"): {
        "pricing": "packages", "agency": "main", "legit": "main", "instant": "real", "views_reels": "views",
    },
    ("tr", "instagram"): {
        "real": "main", "pricing": "packages", "agency": "main", "non_drop": "main", "guide_speed": "main",
        "instant": "guide_buy", "likes_monthly": "likes", "likes_gradual": "likes", "likes_reels": "likes",
        "views_reels": "views", "views_story": "views", "comments_custom": "comments", "blog_choose_likes": "likes",
        "blog_still_buy": "likes", "blog_comment_limit": "comments", "blog_more_views": "views", "legit": "guide_buy",
    },
    ("tr", "tiktok"): {
        "real": "main", "pricing": "packages", "agency": "main", "non_drop": "main", "guide_speed": "main",
        "instant": "guide_buy", "legit": "guide_buy", "likes_monthly": "likes", "likes_gradual": "likes", "likes_reels": "likes",
        "views_reels": "views", "views_story": "views", "comments_custom": "comments", "blog_choose_likes": "likes",
        "blog_still_buy": "likes", "blog_comment_limit": "comments", "blog_more_views": "views",
    },
}
CREATORS_MERGED = {"guide_small": "main", "guide_red_flags": "guide_signed"}    # both languages
WEBSITE_MERGED = {"leads": "main"}                                              # both languages
_CASE = re.compile(r"^/calismalarimiz/([-\w]+)/$")


def merged_into(code, page, platform):
    """Rule of 2026-12-22: the follower page that answers this page's searches while the page is kept out of Google."""
    from apps.growth.constants import PACKAGE_PAGES

    if page in PACKAGE_PAGES or page.startswith("geo:"):
        return "main"
    return MERGED.get((code, platform), {}).get(page, page)


def answered_by(code, page, platform):
    """The follower page Google gets for this page's searches: the page itself, unless the closing is on and the
    page was merged into another one."""
    return merged_into(code, page, platform) if CLOSING else page


@lru_cache(maxsize=1)
def _closed_paths():
    from django.urls import reverse

    from apps.growth.content import creator_path, page_path, routes
    from apps.intl import offers
    from apps.intl.content import SECTOR_KEYS
    from apps.intl.content import page_path as intl_path
    from apps.seo.cities import CITIES_ALPHA
    from apps.seo.sectors import SECTORS
    from apps.seo.services import CLUSTERS

    paths = {"/" + route for route, code, page, platform in routes() if merged_into(code, page, platform) != page}
    paths |= {creator_path(code, page) for code in OPEN_LANGS for page in CREATORS_MERGED}
    paths |= {offers.path(code, key) for code in OPEN_LANGS for key in WEBSITE_MERGED}
    paths |= {reverse("seo:city", args=[cluster.slug, city.slug]) for cluster in CLUSTERS for city in CITIES_ALPHA}
    paths |= {reverse("seo:sector", args=[sector.slug]) for sector in SECTORS}
    paths |= {intl_path(code, f"sector:{key}") for code in OPEN_LANGS if code != "tr" for key in SECTOR_KEYS}
    paths.add(reverse("seo:regions"))
    return frozenset(paths)


def _bare_case(path):
    """A portfolio page without a story yet (nothing on it that its card doesn't say)."""
    match = _CASE.match(path)
    if not match:
        return False
    from apps.works.models import CaseStudy

    case = CaseStudy.objects.filter(slug=match[1]).only("challenge", "approach", "result").first()
    return case is not None and not case.has_story


def was_closed(path):
    """Whether the rule of 2026-12-22 keeps this page out of Google (it did until 2026-12-24)."""
    return bool(_CLOSED_LANG.match(path)) or path in _closed_paths() or _bare_case(path)


def closed(path):
    """Whether this page is kept out of Google today: none is while CLOSING is off."""
    return CLOSING and was_closed(path)


def open_alternates(alternates):
    """An hreflang set without the pages kept out of Google."""
    return [(code, path) for code, path in alternates or [] if not closed(path)]
