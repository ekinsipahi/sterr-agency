from urllib.parse import quote

from django.conf import settings
from django.core.cache import cache
from django.http import Http404, HttpResponsePermanentRedirect
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import translation
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods, require_POST

from apps.core import turnstile
from apps.core.google import closed
from apps.core.languages import DEFAULT, LANG_BY_CODE
from apps.core.models import Testimonial
from apps.core.visitor import client_ip, limit_key
from apps.dental.languages import page_path as dental_path
from apps.growth.content import CONTENT as GROWTH_CONTENT
from apps.growth.content import FOLLOWERS_NAV, UI, followers_menu
from apps.growth.content import page_path as growth_path
from apps.leads.ga4 import hashed_user_data

from .about import FOUNDER_INSTAGRAM
from .content import (CLUSTER_KEYS, CONTENT, GUIDE_KEYS, PAGE_KEYS, ROOT_LANG, SECTOR_KEYS, alternates, company_page, fill, is_active,
                      lang_links, page_path, resolve)
from . import checkout as plans
from .forms import IntlLeadForm
from .offers import AI as OFFER_AI
from .offers import path as offer_path
from .hubs import HUBS
from .notifications import notify_intl_lead
from .pricing import price_for

RATE_LIMIT, RATE_WINDOW = 5, 60 * 60

# Our live projects, captions come from ui[<key>].
WORK = [
    {"key": "work_dt", "name": "dentaltourism.tr", "url": "https://dentaltourism.tr/", "img": "img/works/dentaltourism.webp"},
    {"key": "work_clinic", "name": "drdevrim.com", "url": "https://drdevrim.com/", "img": "img/works/drdevrim.webp"},
]


def _website(code):
    """(url, label) of the website offer's main page in this language, or None."""
    from . import offers
    if code not in offers.OFFER_LANGS:
        return None
    return offers.path(code, "main"), offers.OFFERS[code]["pages"]["main"]["nav"]


def _home(code):
    """Where the logo leads: the agency home, or, in a language whose agency pages are retired,
    that language's follower pages (which keep this shell)."""
    if is_active(code):
        return page_path(code, "home")
    for platform, langs in GROWTH_CONTENT.items():
        if code in langs:
            return growth_path(code, "main", platform)
    return page_path(DEFAULT, "home")


def _base_context(code, key, form=None):
    price = price_for(code)
    data = fill(CONTENT[code], price=price["display"], currency=price["currency"])
    ui = data["ui"]
    path = page_path(code, key)
    if form is None:
        form = IntlLeadForm(initial={"interest": key.partition(":")[2] if key.startswith("cluster:") else "dijital-pazarlama-ajansi"})
        form.localize(ui)
    return {
        "L": LANG_BY_CODE[code],
        "agency": is_active(code),   # False: the shell shows no links to this language's agency pages
        "key": key,
        "c": data,
        "ui": ui,
        "price": price,
        "form": form,
        "current_lang": LANG_BY_CODE[code],
        "crumb_home": ("Home" if code == "en" else "Sterr Agency", _home(code)),
        "lang_links": lang_links(key),
        "alternates": alternates(key),
        "canonical_url": settings.SITE_URL + path,
        "company_page": company_page(code),
        "og_locale": LANG_BY_CODE[code].og_locale,
        "whatsapp_url": f"https://wa.me/{settings.WHATSAPP_NUMBER}?text={quote(ui['wa_text'])}",
        "urls": {
            "home": _home(code),
            "sectors": page_path(code, "sectors"),
            "guides": page_path(code, "guides"),
            "about": page_path(code, "about"),
            "dental": dental_path(code, "hub"),
            "website": _website(code),
            "clusters": [(data["clusters"][k], page_path(code, f"cluster:{k}")) for k in CLUSTER_KEYS],
            # Each industry's own page; while it is kept out of Google (apps/core/google.py), its section of the industries page.
            "sector_list": [(data["sectors"][k], f"{page_path(code, 'sectors')}#{data['sectors'][k]['slug']}"
                             if closed(page_path(code, f"sector:{k}")) else page_path(code, f"sector:{k}")) for k in SECTOR_KEYS],
            "guide_list": [(data["guides"][k], page_path(code, f"guide:{k}")) for k in GUIDE_KEYS],
        },
        "tiers": [(n, t, f, amount, key) for (n, t, f), amount, key in zip(ui["tiers"], price["tiers"], plans.TIER_KEYS)],
        "checkout": plans.enabled(code),   # 'Start now' buttons that lead to Stripe (English plans)
        "ai": OFFER_AI.get(code) if is_active(code) else None,   # 'Google & AI visibility' above the plans
        "work": WORK,
        "followers_nav": FOLLOWERS_NAV.get(code, ""),
        "followers_menu": followers_menu(code),
        "testimonials": Testimonial.objects.filter(is_published=True)[:6],
    }


def _render(request, code, key, form=None, status=200):
    ctx = _base_context(code, key, form)
    ctx["refused"] = plans.refused_text(request)
    data = ctx["c"]
    kind, _, slug = key.partition(":")
    # The website pages, linked under the Google and AI block (the website pages link to each other themselves).
    ctx["ai_links"] = [(label, offer_path(code, k)) for k, label in (ctx["ai"] or {}).get("links", ())]
    if kind == "home":
        ctx.update(p=data["home"], faqs=data["home"]["faqs"], template="intl/home.html")
    elif kind == "cluster":
        hub = fill(HUBS.get(code, {}).get(slug, {}), price=ctx["price"]["display"])
        ctx.update(p=data["clusters"][slug], hub=hub, faqs=hub.get("faqs") or data["clusters"][slug]["faqs"], template="intl/cluster.html",
                   others=[(cl, url) for cl, url in ctx["urls"]["clusters"] if cl is not data["clusters"][slug]])
    elif kind == "sectors":
        hub = HUBS.get(code, {}).get("sectors", {})
        ctx.update(p=data["sectors_index"], hub=hub, faqs=hub.get("faqs"), template="intl/sectors.html",
                   sectors=[data["sectors"][k] for k in SECTOR_KEYS])
    elif kind == "sector":
        ctx.update(p=data["sectors"][slug], faqs=data["sectors"][slug]["faqs"], template="intl/sector.html",
                   others=[(data["sectors"][k], page_path(code, f"sector:{k}")) for k in SECTOR_KEYS if k != slug])
    elif kind == "guides":
        hub = HUBS.get(code, {}).get("guides", {})
        ctx.update(p=data["guides_index"], hub=hub, faqs=hub.get("faqs"), template="intl/guides.html")
    elif kind == "about":
        ctx.update(p=data["about"], a=data["about"], faqs=None, template="intl/about.html",
                   instagram=FOUNDER_INSTAGRAM, contact_label=ctx["ui"]["contact"], proof="intl/_work.html")
    else:
        guide, more = data["guides"][slug], HUBS.get(code, {}).get(key, {})
        ctx.update(p={**guide, "body": [*guide["body"], *more.get("blocks", ())]}, faqs=[*guide["faqs"], *more.get("faqs", ())],
                   template="intl/guide.html", others=[(g, url) for g, url in ctx["urls"]["guide_list"] if g is not guide][:3])
    # Breadcrumbs (partials/breadcrumbs.html): every page but the home page.
    ui, own = ctx["ui"], {"cluster": lambda: ctx["p"]["name"], "sectors": lambda: ctx["ui"]["eyebrow_sectors"],
                          "guides": lambda: ctx["ui"]["eyebrow_guides"], "about": lambda: ctx["p"]["nav"]}
    if kind in own:
        ctx["crumbs"] = [(own[kind](), None)]
    elif kind == "guide":
        ctx.update(crumbs=[(ui["eyebrow_guides"], ctx["urls"]["guides"]), (ctx["p"]["h1"], None)], crumbs_short=True)
    return render(request, ctx["template"], ctx, status=status)


def root(request):
    """sterragency.com/: the English home (the Turkish one is /tr/)."""
    return _render(request, ROOT_LANG, "home")


def offer(request, lang, key):
    """The website + customer acquisition pages (apps.intl.offers), Turkish at the root, English under /en/."""
    from apps.core.models import Package

    from . import offers

    price = offers.lowest_price(lang)
    ou, p = offers.page(lang, key, price)
    if lang == "tr":
        ctx = {"base_template": "base.html", "packages": Package.objects.filter(is_active=True), "ai": offers.AI["tr"]}
    else:
        ctx = _base_context(lang, "home")
        ctx["base_template"] = "intl/base.html"
    ctx.update({
        "code": lang, "current_lang": LANG_BY_CODE[lang], "offer_key": key, "ou": ou, "p": p, "faqs": p["faqs"],
        "canonical_url": settings.SITE_URL + offers.path(lang, key),
        "alternates": offers.alternates(key), "lang_links": offers.lang_links(key),
        "full": key in ("main", "leads", "trades"),   # what we build and the steps; the cost and AI pages keep to their question
        "others": [{"url": offers.path(lang, k), "p": offers.page(lang, k, price)[1]} for k in offers.keys(lang)
                   if k != key and not closed(offers.path(lang, k))],
        "crumbs": [(p["nav"], None)] if key == "main" else [(offers.OFFERS[lang]["pages"]["main"]["nav"], offers.path(lang, "main")), (p["nav"], None)],
        "og_locale": LANG_BY_CODE[lang].og_locale,
        "money_plan": p.get("plan") or {},   # the plan whose price the currency switch changes (none on most pages)
        "refused": plans.refused_text(request),
    })
    return render(request, "intl/offer.html", ctx)



def intl_page(request, lang, first=None, second=None):
    key = resolve(lang, first, second)
    if key is None:
        raise Http404
    if lang == ROOT_LANG and key == "home":
        # /en/ moved to the site root for good.
        query = request.META.get("QUERY_STRING", "")
        return HttpResponsePermanentRedirect("/" + (f"?{query}" if query else ""))
    if not is_active(lang):
        # A retired language: the same page in English, for good.
        query = request.META.get("QUERY_STRING", "")
        return HttpResponsePermanentRedirect(page_path(DEFAULT, key) + (f"?{query}" if query else ""))
    return _render(request, lang, key)


@require_http_methods(["GET", "POST"])
def checkout(request):
    """'Start now' on a website plan (POST), and the way on to Stripe once the visitor has signed in (GET)."""
    if request.method == "GET":
        choice = plans.kept(request)
        return plans.go_on(request, choice) if choice else redirect("/#pricing")
    back = request.POST.get("back", "")
    if not back.startswith("/") or not url_has_allowed_host_and_scheme(back, allowed_hosts=None):
        back = "/"
    choice = {"plan": request.POST.get("plan", ""), "currency": request.POST.get("currency", "usd"), "back": back}
    if not plans.valid(choice):
        return redirect(f"{back}#contact")
    if not turnstile.passed(request, "plan"):
        return redirect(f"{back}?error=bot#pricing")
    request.session[plans.KEPT] = choice
    return plans.go_on(request, choice)


@require_POST
def send(request):
    code = request.POST.get("lang")
    if code not in CONTENT:
        raise Http404
    key = request.POST.get("page_key")
    if key not in PAGE_KEYS:
        key = "home"
    ui = CONTENT[code]["ui"]
    thanks = f"{reverse('intl:thanks')}?lang={code}"
    with translation.override(LANG_BY_CODE[code].django):
        form = IntlLeadForm(request.POST).localize(ui)
        if form.is_spam():
            return redirect(thanks)
        rate_key = f"intl-rate:{limit_key(request)}"
        if cache.get(rate_key, 0) >= RATE_LIMIT:
            form.add_error(None, ui["err_rate"])
        if not form.errors and form.is_valid() and not turnstile.passed(request, "contact"):
            form.add_error(None, UI[code]["err_bot"])
        if not form.errors and form.is_valid():
            price = price_for(code)
            lead = form.save(commit=False)
            lead.lang = code
            lead.ip = client_ip(request)
            lead.quoted_price = price["display"]
            lead.usd_price = price["usd"]
            lead.source_page = request.POST.get("source_page", "")[:300]
            for field in ("utm_source", "utm_medium", "utm_campaign", "gclid"):
                setattr(lead, field, request.POST.get(field, "")[:150])
            lead.save()
            cache.set(rate_key, cache.get(rate_key, 0) + 1, RATE_WINDOW)
            lead.notified = notify_intl_lead(lead)
            lead.save(update_fields=["notified"])
            request.session["lead_event"] = {
                "lead_id": f"intl-{lead.pk}",
                "form_id": "intl_agency",
                "language": code,
                "lead_country": lead.country[:40],
                "service": lead.interest,
                "value": price["usd"],
                "currency": "USD",
                "user_data": hashed_user_data(lead.email, lead.phone),
            }
            return redirect(thanks)
        response = _render(request, code, key, form=form, status=400)
    return response


def not_found(request):
    """The 404 page in English, for everyone whose browser does not ask for Turkish (apps/core/views.py)."""
    ctx = _base_context(DEFAULT, "home")
    ctx.update(p=ctx["c"]["home"], nav_cta_href=ctx["urls"]["home"] + "#contact")
    del ctx["canonical_url"]   # not the home page's: the address that was asked for, from the context processor
    return render(request, "intl/not_found.html", ctx, status=404)


def thanks(request):
    code = request.GET.get("lang")
    if code not in CONTENT:
        raise Http404
    ctx = _base_context(code, "home")
    ctx.update(p=ctx["c"]["home"], lead_event=request.session.pop("lead_event", None))
    return render(request, "intl/thanks.html", ctx)
