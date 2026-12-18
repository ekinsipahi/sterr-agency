from django.urls import path, re_path

from apps.core.languages import INTL_CODES

from . import views
from .offers import routes as offer_routes

app_name = "intl"
LANG_RE = "|".join(INTL_CODES)

urlpatterns = [
    path("", views.root, name="root"),
] + [
    # The website + customer acquisition pages, before the /<lang>/<first>/ pattern that would swallow them.
    path(route, views.offer, {"lang": code, "key": key}, name=f"offer_{code}_{key}") for route, code, key in offer_routes()
] + [
    path("intl/send/", views.send, name="send"),
    path("intl/checkout/", views.checkout, name="checkout"),
    path("intl/thank-you/", views.thanks, name="thanks"),
    re_path(rf"^(?P<lang>{LANG_RE})/(?:(?P<first>[-a-z0-9]+)/)?(?:(?P<second>[-a-z0-9]+)/)?$", views.intl_page, name="page"),
]
