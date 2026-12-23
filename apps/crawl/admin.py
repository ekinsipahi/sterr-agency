from django.contrib import admin
from django.shortcuts import render

from . import recorder, report
from .models import CrawlHit, CrawlReport


class ReadOnly(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CrawlReport)
class CrawlReportAdmin(ReadOnly):
    def changelist_view(self, request, extra_context=None):
        sites = dict(CrawlHit.SITES)
        site = request.GET.get("site") if request.GET.get("site") in sites else "sterragency"
        days = {str(number): number for number, _ in report.PERIODS}.get(request.GET.get("days"), 7)
        recorder.flush()    # what this process still holds in memory belongs in the report too
        return render(request, "admin/crawl/report.html", {
            **self.admin_site.each_context(request), "title": "Googlebot raporu", "opts": self.model._meta, "sites": CrawlHit.SITES,
            "periods": report.PERIODS, "domain": sites[site], "r": report.build(site, days)})


@admin.register(CrawlHit)
class CrawlHitAdmin(ReadOnly):
    list_display = ["day", "site", "bot", "verified", "status", "path", "closed", "hits", "average_ms", "last_seen"]
    list_filter = ["site", "group", "verified", "kind", "closed", "status", "bot", "day"]
    search_fields = ["path"]
    list_per_page = 100
    show_full_result_count = False

    @admin.display(description="Ort. süre (ms)")
    def average_ms(self, obj):
        return round(obj.ms_total / obj.hits) if obj.hits else "—"
