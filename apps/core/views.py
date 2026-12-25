from django.conf import settings
from django.http import Http404, HttpResponse, HttpResponsePermanentRedirect, HttpResponseRedirect
from django.templatetags.static import static
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.cache import cache_page

from apps.core.languages import is_public
from apps.dental.languages import PAGES, alternates, page_path, public_langs
from apps.intl.about import ABOUT, FOUNDER_INSTAGRAM
from apps.intl.content import PAGE_KEYS as INTL_PAGE_KEYS
from apps.intl.content import active_codes as intl_active_codes
from apps.intl.content import alternates as intl_alternates
from apps.intl.content import page_path as intl_path
from apps.seo.cities import CITIES_ALPHA
from apps.seo.guides import GUIDES
from apps.seo.sectors import SECTORS
from apps.seo.services import CLUSTERS
from apps.works.models import CaseStudy

from . import google
from .models import Package, SiteSettings, Testimonial

HOME_FAQS = [
    ("Paketleriniz ne kadar?", "Paketlerimiz aylık 38.499 ₺'den başlar. Üç seviye sunuyoruz; kapsam, kanal sayısı ve içerik hacmine göre değişir. Reklam bütçesi hizmet bedelinden ayrıdır ve doğrudan platformlara ödenir."),
    ("Nasıl faturalandırıyorsunuz?", "Aylık abonelik modeliyle çalışıyoruz. Ödeme her ayın başında, o ayın hizmeti başlamadan peşin alınır. Sonuçları her ay raporluyoruz."),
    ("Hangi şehirlerde hizmet veriyorsunuz?", "Türkiye'nin 81 ilinin tamamında. Strateji ve raporlama online yürür; içerik çekimi gerektiğinde ekibimiz bulunduğunuz yere gelir."),
    ("İçeriğimiz yok, yine de çalışabilir miyiz?", "Kesinlikle. Özel içerik ekibimiz çekim, kurgu ve metin üretimini üstlenir. Sizden yalnızca işinizi anlatmanızı isteriz."),
    ("Neden bir başvuru formu var?", "Çünkü her işletmeyle çalışmıyoruz. Kapasitemizi, gerçekten büyümek isteyen ve sistemimizden fayda görecek işletmelere ayırıyoruz. Formu dolduran herkese cevap veriyoruz, uygun olmadığımızda da."),
    ("Sonuçları nasıl takip edeceğim?", "Her ay; gelen talepleri, reklam harcamasını, müşteri başı maliyeti ve organik büyümeyi gösteren bir rapor alırsınız. Analytics ve reklam panellerine erişiminiz her zaman sizde kalır."),
]

PACKAGE_FAQS = [
    HOME_FAQS[1],
    ("Fiyatlara KDV dahil mi?", "Hayır. KDV, sayfada gördüğünüz fiyatların üzerine eklenir."),
    ("Reklam bütçesi ne kadar olmalı?", "Sabit bir rakam yok. Bir müşteri size ne kazandırıyor ve ayda kaç yeni müşteri karşılayabilirsiniz? Bütçeyi bu iki cevaptan çıkarırız. Küçük başlayıp çalışan reklamı büyütmek, baştan yüksek bütçe harcamaktan iyidir."),
    ("Sözleşme süresi ne kadar?", "Aylık abonelikle çalışıyoruz. İçeriğin ve reklamın yerine oturması için en az üç ay planlamanızı öneririz."),
    ("Dijital pazarlama paketleri neden bu kadar farklı fiyatlarda?", "Aynı adla çok farklı işler satıldığı için. Yalnızca gönderi paylaşan bir paketle reklamı, çekimi, mesajları ve raporu üstlenen bir paketi fiyatına bakarak karşılaştıramazsınız. Teklif alırken içerik adedini, kanal sayısını ve raporda satışla ilgili bir rakam olup olmadığını sorun."),
]


def home(request):
    return render(request, "core/home.html", {
        "packages": Package.objects.filter(is_active=True),
        "cases": CaseStudy.objects.filter(is_published=True, is_featured=True)[:3],
        "testimonials": Testimonial.objects.filter(is_published=True)[:6],
        "sectors": SECTORS,
        "faqs": HOME_FAQS,
        "clusters": CLUSTERS,
    })


def services(request):
    return render(request, "core/services.html", {"clusters": CLUSTERS, "sectors": SECTORS, "crumbs": [("Hizmetler", None)]})


def packages(request):
    return render(request, "core/packages.html", {
        "packages": Package.objects.filter(is_active=True),
        "faqs": PACKAGE_FAQS,
        "crumbs": [("Paketler", None)],
    })


def method(request):
    return render(request, "core/method.html", {"crumbs": [("Yöntem", None)]})


def about(request):
    return render(request, "core/about.html", {
        "a": ABOUT["tr"], "instagram": FOUNDER_INSTAGRAM, "contact_label": "İletişim", "proof": "core/_about_proof.html",
        "crumbs": [(ABOUT["tr"]["nav"], None)],
        "cases": CaseStudy.objects.filter(is_published=True, is_featured=True)[:3],
    })


def legal(request, template):
    return render(request, f"legal/{template}.html")


def robots_txt(request):
    lines = [
        "User-agent: *",
        "Disallow: /admin/",
        "Disallow: /basvuru/gonder/",
        "Disallow: /basvuru/tesekkurler/",
        "Disallow: /dental-tourism/send/",
        "Disallow: /dental-tourism/thank-you/",
        "Disallow: /intl/",
        "Disallow: /growth/",
        "Disallow: /account/",
        "",
        f"Sitemap: {settings.SITE_URL}/sitemap.xml",
    ]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain")


# We tell Bing about changed pages ourselves (IndexNow; ChatGPT search and Copilot read Bing's index). The file
# /<key>.txt shows that the list comes from this site. Not a secret: everybody may open the file.
INDEXNOW_KEY = "87cdf42e749d18f68ea44fc1681126b9"


def indexnow_key(request):
    return HttpResponse(INDEXNOW_KEY, content_type="text/plain")


def sitemap_urls():
    """(path, priority) pairs for every indexable page."""
    urls = [(reverse("core:home"), "1.0")]
    for name in ("core:services", "core:packages", "core:method", "core:about", "works:list",
                 "seo:sectors", "seo:guides", "seo:regions", "leads:apply"):
        urls.append((reverse(name), "0.8"))
    for name in ("core:privacy", "core:terms", "core:kvkk", "core:cookies"):
        urls.append((reverse(name), "0.2"))
    urls += [(reverse("seo:sector", args=[s.slug]), "0.7") for s in SECTORS]
    urls += [(reverse("seo:guide", args=[g.slug]), "0.6") for g in GUIDES]
    urls += [(c.get_absolute_url(), "0.6") for c in CaseStudy.objects.filter(is_published=True)]
    for cluster in CLUSTERS:
        urls.append((reverse("seo:cluster", args=[cluster.slug]), "0.9"))
        urls += [(reverse("seo:city", args=[cluster.slug, city.slug]), "0.7") for city in CITIES_ALPHA]
    return urls


def dental_sitemap_urls():
    """(path, priority, alternates) for the dental tourism pages of the public languages."""
    return [
        (page_path(lang.code, page), "0.9" if page == "hub" else "0.8", alternates(page))
        for page in PAGES for lang in public_langs()
    ]


def intl_sitemap_urls():
    """(path, priority, alternates) for the agency pages of the public languages (settings.AGENCY_LANGS)."""
    prio = {"home": "1.0", "cluster": "0.9", "sectors": "0.7", "sector": "0.7", "guides": "0.6", "guide": "0.6", "about": "0.5"}
    return [
        (intl_path(code, key), prio[key.partition(":")[0]], intl_alternates(key))
        for key in INTL_PAGE_KEYS for code in intl_active_codes()
    ]


def growth_sitemap_urls():
    """(path, priority, alternates, section) for the follower pages in every language, the
    promotion pages of the indexed languages and the creators hub in the public languages."""
    from apps.growth.content import alternates as growth_alternates, routes as growth_routes
    prio = {"main": "0.9", "packages": "0.9", "likes": "0.9", "views": "0.9", "comments": "0.8", "real": "0.8", "pricing": "0.8",
            "views_reels": "0.8", "blog_choose_likes": "0.8", "likes_monthly": "0.8", "agency": "0.7", "geo": "0.7"}
    from apps.growth.content import creator_alternates, creator_routes
    rows = [("/" + route, prio.get(page.partition(":")[0], "0.6"), growth_alternates(page, platform), platform)
            for route, code, page, platform in growth_routes()]
    from apps.growth import promo
    rows += [("/" + route, "0.9", promo.alternates(platform), "promotion")
             for route, code, platform in promo.routes() if promo.indexed(code)]
    return rows + [("/" + route, "0.8" if page == "main" else "0.6", creator_alternates(page), "creators")
                   for route, code, page in creator_routes() if is_public(code)]


def website_sitemap_urls():
    """(path, priority, alternates) for the website + customer acquisition pages (apps.intl.offers)."""
    from apps.intl import offers
    return [("/" + route, "0.9" if key != "ai" else "0.7", offers.alternates(key)) for route, code, key in offers.routes()]


def _url(site, path, prio, alts=None, lastmod=""):
    links = "".join(f'<xhtml:link rel="alternate" hreflang="{c}" href="{site}{a}"/>' for c, a in google.open_alternates(alts))
    stamp = f"<lastmod>{lastmod}</lastmod>" if lastmod else ""
    return f"<url><loc>{site}{path}</loc>{stamp}<priority>{prio}</priority>{links}</url>"


# While the closing is on (apps/core/google.py, off since 2026-12-24), the pages kept out of Google have a sitemap of
# their own, with the date they changed. Google recrawls them sooner and sees the noindex; Search Console reports them
# as "submitted URL marked noindex": expected. Bing and ChatGPT, which keep sending visitors to these pages, find them
# there. With the closing off that list is empty and leaves the index; the pages are in the regular sitemaps again,
# stamped with the day they were reopened.
REMOVED_SECTION = "removed-from-google"
REMOVED_ON = "2026-12-23"
# The day the texts of the open pages last changed (all of them, compared with the live site before the release),
# so that Google comes back for them soon. Give it a new date only after a change on most pages: a date that
# moves without a new text teaches Google to ignore it.
CHANGED_ON = "2026-12-23"
# Pages whose text changed after those days: the searches people still find them with were written on them. The first
# step (2026-12-24) is listed for the pages that never left Google only, since the others came back that day and carry
# REOPENED_ON anyway; the second step (2026-12-25) wrote on six English pages. Add a page only when a sentence on it
# really changed that day.
WRITTEN_ON = {
    **dict.fromkeys((
        "/dijital-pazarlama-ajansi/", "/en/guides/digital-marketing-agency-pricing/",
        "/en/guides/social-media-agency-contract/", "/en/guides/social-media-agency-pricing/",
        "/en/guides/what-is-a-digital-marketing-specialist/", "/en/guides/what-is-a-social-media-agency/",
        "/en/influencer-agency/", "/en/influencer-agency/what-does-an-influencer-agency-do/", "/en/instagram-followers/",
        "/en/instagram-followers/how-much-does-instagram-pay-for-views/",
        "/en/instagram-followers/how-to-buy-instagram-likes/", "/en/instagram-followers/instagram-growth-agency/",
        "/en/instagram-followers/pricing/", "/en/instagram-followers/real-active-followers/",
        "/en/instagram-followers/should-you-buy-instagram-followers/", "/en/instagram-likes-packages/gradual-delivery/",
        "/en/instagram-packages/", "/en/instagram-promotion/", "/en/tiktok-followers/", "/en/tiktok-followers/pricing/",
        "/en/tiktok-followers/should-you-buy-tiktok-followers/", "/en/tiktok-likes-packages/", "/en/tiktok-packages/",
        "/en/tiktok-promotion/", "/influencer-ajansi/", "/rehber/dijital-pazarlama-ajansi-fiyatlari/",
        "/rehber/sosyal-medya-ajansi-fiyatlari/", "/rehber/sosyal-medya-ajansi-nedir/", "/sosyal-medya-ajansi/",
    ), "2026-12-24"),
    **dict.fromkeys((
        "/en/instagram-followers/real-active-followers/", "/en/tiktok-followers/real-active-followers/",
        "/en/tiktok-followers/is-sterr-legit/", "/en/tiktok-packages/", "/en/instagram-promotion/", "/en/tiktok-promotion/",
    ), "2026-12-25"),
}


def _sections():
    """Sitemap sections, one file each, so Search Console reports them separately. While the closing is on, the
    pages kept out of Google are only in REMOVED_SECTION."""
    sections = _all_sections()
    out = {name: (lambda rows=rows: [row for row in rows() if not google.closed(row[0])]) for name, rows in sections.items()}
    if google.CLOSING:
        out[REMOVED_SECTION] = lambda: [(row[0], row[1], None) for rows in sections.values()
                                        for row in rows() if google.closed(row[0])]
    return out


def _lastmod(name, path):
    if name == REMOVED_SECTION:
        return REMOVED_ON
    if path in WRITTEN_ON:
        return WRITTEN_ON[path]
    return google.REOPENED_ON if not google.CLOSING and google.was_closed(path) else CHANGED_ON


def open_paths():
    """Every page Google gets, in sitemap order (the admin's Googlebot report compares its visits with them)."""
    return list(dict.fromkeys(row[0] for name, rows in _sections().items() if name != REMOVED_SECTION for row in rows()))


def _all_sections():
    tr_alts = {intl_path("tr", key): intl_alternates(key) for key in INTL_PAGE_KEYS}
    growth = growth_sitemap_urls()
    return {
        "pages": lambda: [(path, prio, tr_alts.get(path)) for path, prio in sitemap_urls()],
        "agency": intl_sitemap_urls,
        "dental-tourism": dental_sitemap_urls,
        "instagram-followers": lambda: [row for row in growth if row[3] == "instagram"],
        "tiktok-followers": lambda: [row for row in growth if row[3] == "tiktok"],
        "youtube-subscribers": lambda: [row for row in growth if row[3] == "youtube"],
        "creators": lambda: [row for row in growth if row[3] == "creators"],
        "promotion": lambda: [row for row in growth if row[3] == "promotion"],
        "website": website_sitemap_urls,
    }


@cache_page(60 * 60)
def sitemap_xml(request):
    """Sitemap index pointing at one sitemap per section."""
    site = settings.SITE_URL
    items = "".join(f"<sitemap><loc>{site}{reverse('core:sitemap_section', args=[name])}</loc></sitemap>" for name in _sections())
    xml = ('<?xml version="1.0" encoding="UTF-8"?>'
           f'<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{items}</sitemapindex>')
    return HttpResponse(xml, content_type="application/xml")


@cache_page(60 * 60)
def sitemap_section(request, name):
    rows = _sections().get(name)
    if rows is None:
        raise Http404
    site = settings.SITE_URL
    body = "".join(_url(site, row[0], row[1], row[2], _lastmod(name, row[0])) for row in rows())
    xml = ('<?xml version="1.0" encoding="UTF-8"?>'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">'
           f"{body}</urlset>")
    return HttpResponse(xml, content_type="application/xml")


def page_not_found(request, exception):
    return render(request, "404.html", status=404)


def favicon_ico(request):
    # Browsers and crawlers request /favicon.ico at the root regardless of <link> tags.
    return HttpResponsePermanentRedirect(static("img/favicon.ico"))


def review_redirect(request):
    """sterragency.com/yorum/ → Google 'write a review' link, easy to send to clients."""
    url = SiteSettings.load().google_review_url or SiteSettings.load().google_business_url
    if not url:
        raise Http404
    return HttpResponseRedirect(url)
