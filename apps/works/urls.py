from django.urls import path
from django.views.generic import RedirectView

from . import views

app_name = "works"

urlpatterns = [
    path("calismalarimiz/", views.case_list, name="list"),
    path("calismalarimiz/devrimbirikensipahi-yerel-seo/",
         RedirectView.as_view(url="/calismalarimiz/devrimbirikensipahi-klinik-sitesi/", permanent=True)),
    # A story that is no longer told; its address leads to the list instead of a 404 (owner, 2026-12-25).
    path("calismalarimiz/linksterr-saas-3000-kullanici/",
         RedirectView.as_view(url="/calismalarimiz/", permanent=True)),
    path("calismalarimiz/<slug:slug>/", views.case_detail, name="detail"),
]
