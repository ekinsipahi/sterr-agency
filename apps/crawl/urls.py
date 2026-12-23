from django.urls import path

from . import views

app_name = "crawl"

urlpatterns = [path("api/crawl/", views.intake, name="intake")]
