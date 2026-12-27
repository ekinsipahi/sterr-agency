from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, render
from django.urls import path, reverse
from django.utils.html import format_html

from . import evidence, gate, linksterr
from .constants import PROFILE_URL, SITE_KEY
from .models import AccountActivity, AgencySubscription, Customer, Dispute, FollowerOrder, StripeEvent, SubscriptionStat


def _on_its_site(site, path):
    """The admin accounts and the paths are the same on both sites: a row of the other one opens there."""
    return path if site in ("", SITE_KEY) else f"https://{site}{path}"   # "": an account made by hand, before any site


def _panel_link(site, user_id, lang):
    """Opens the customer's dashboard read-only (staff only; nobody signs in as the customer)."""
    if not user_id:
        return "-"
    return format_html('<a href="{}?lang={}" target="_blank" rel="noopener">Paneli gör</a>',
                       _on_its_site(site, reverse("growth:view_as", args=[user_id])), lang or "en")


class StatInline(admin.TabularInline):
    model = SubscriptionStat
    extra = 0
    fields = ("date", "followers", "new_followers", "likes", "comments", "impressions", "visits", "confirms")
    ordering = ("-date",)


class DisputeInline(admin.TabularInline):
    model = Dispute
    extra = 0
    can_delete = False
    fields = readonly_fields = ("dispute_id", "amount", "reason", "status", "due_by", "evidence_staged", "created_at")


@admin.register(AgencySubscription)
class AgencySubscriptionAdmin(admin.ModelAdmin):
    """The one list of all customers' packages, whichever site they came from. Another site's package can be read here;
    it is changed in that site's admin, whose emails and Stripe steps carry the right name."""

    list_display = ("pk", "site", "account", "platform", "status", "renews", "projection_text", "location", "email", "phone", "amount",
                    "created_at", "outstanding_balance", "panel")
    list_filter = ("site", "status", "platform", "cancel_at_period_end", "lang", "created_at")
    search_fields = ("handle", "email", "phone", "location", "stripe_subscription_id", "stripe_customer_id", "stripe_checkout_session_id")
    readonly_fields = ("site", "user", "amount", "started_at", "current_period_end", "cancel_at_period_end", "canceled_at",
                       "cancel_requested_at", "cancel_source", "reminded_for", "last_day_for", "terms_accepted_at", "terms_version",
                       "user_agent", "evidence_link", "panel", "projection_text", "outstanding_balance",
                       "stripe_checkout_session_id", "stripe_subscription_id", "stripe_customer_id", "notified", "mail_error",
                       "ip", "source_page", "utm_source", "utm_medium", "utm_campaign", "gclid", "created_at", "updated_at")
    fieldsets = (
        (None, {"fields": ("site", "platform", "handle", "video_url", "location", "amount", "status", "note")}),
        ("Müşteri", {"fields": ("user", "email", "phone", "lang", "panel", "terms_accepted_at", "terms_version", "user_agent", "evidence_link")}),
        ("Abonelik", {"fields": ("started_at", "current_period_end", "cancel_at_period_end", "cancel_requested_at",
                                 "cancel_source", "canceled_at", "reminded_for", "last_day_for",
                                 "stripe_checkout_session_id", "stripe_subscription_id", "stripe_customer_id")}),
        ("Veriler", {"fields": ("start_followers", "current_followers", "projection_text", "stats_at")}),
        ("Devreden büyüme", {
            "description": "İptal bu bakiyeyi silmez. Hesabı ödeme ve doğrulanmış teslimat kayıtlarından kontrol ederek girin. Bu alanlar otomatik hesaplanan günlük tahminlerden ayrıdır.",
            "fields": ("reconciled_target", "reconciled_delivered", "reconciled_at", "reconciliation_note", "outstanding_balance"),
        }),
        ("E-posta", {"fields": ("notified", "mail_error")}),
        ("Kaynak", {"classes": ("collapse",), "fields": ("ip", "source_page", "utm_source", "utm_medium", "utm_campaign",
                                                       "gclid", "created_at", "updated_at")}),
    )
    inlines = [StatInline, DisputeInline]
    actions = ["sync_linksterr"]

    def get_queryset(self, request):
        return AgencySubscription.every_site.order_by(*(self.get_ordering(request) or ("-created_at",)))

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (obj is None or obj.site == SITE_KEY)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and (obj is None or obj.site == SITE_KEY)

    @admin.action(description="Linksterr'dan günlük verileri çek")
    def sync_linksterr(self, request, queryset):
        if not linksterr.enabled():
            self.message_user(request, "LINKSTERR_AGENCY_TOKEN ayarlı değil.", level="error")
            return
        updated = linksterr.sync(list(queryset.filter(site=SITE_KEY).exclude(started_at=None)), force=True)
        self.message_user(request, f"{updated} abonelik güncellendi.")

    change_list_template = "admin/growth/agencysubscription/change_list.html"   # + "Linksterr kitlesi" button

    def get_urls(self):
        return [path("<int:pk>/evidence/", self.admin_site.admin_view(self.evidence_view),
                     name="growth_agencysubscription_evidence"),
                path("linksterr-audience/", self.admin_site.admin_view(self.audience_view),
                     name="growth_agencysubscription_audience")] + super().get_urls()

    def audience_view(self, request):
        """Linksterr's audience by language and country, % of the last 30 days (owner 2026-12-19): which audiences
        a package can actually reach before it is sold."""
        if not self.has_view_permission(request):
            raise PermissionDenied
        data = linksterr.audience(force=request.GET.get("refresh") == "1")
        return render(request, "admin/growth/audience.html", {**self.admin_site.each_context(request), "data": data,
                                                               "enabled": linksterr.enabled(),
                                                               "title": "Linksterr kitlesi: dil ve ülke"})

    def evidence_view(self, request, pk):
        if not self.has_view_permission(request):
            raise PermissionDenied
        sub = get_object_or_404(AgencySubscription, pk=pk)
        linksterr.sync([sub], force=True)
        fields = [(name.replace("_", " ").capitalize(), text) for name, text in evidence.build(sub).items()]
        return render(request, "admin/growth/evidence.html", {**self.admin_site.each_context(request), "sub": sub,
                                                               "fields": fields, "title": f"Kanıt paketi: @{sub.handle}"})

    @admin.display(description="Dispute kanıtı")
    def evidence_link(self, obj):
        if not obj.pk:
            return "-"
        return format_html('<a href="{}" target="_blank">Kanıt paketini aç (yazdır / PDF)</a>',
                           _on_its_site(obj.site, reverse("admin:growth_agencysubscription_evidence", args=[obj.pk])))

    @admin.display(description="Hesap", ordering="handle")
    def account(self, obj):
        if not obj.handle:   # another site's package, paid: its customer still has to give the username in the dashboard
            return "KULLANICI ADI EKSİK"
        return format_html('<a href="{}" target="_blank" rel="noopener">@{}</a>', PROFILE_URL[obj.platform].format(obj.handle), obj.handle)

    @admin.display(description="Müşteri paneli")
    def panel(self, obj):
        return _panel_link(obj.site, obj.user_id, obj.lang)

    @admin.display(description="Kalan takipçi")
    def outstanding_balance(self, obj):
        return obj.outstanding_followers if obj.outstanding_followers is not None else "Henüz doğrulanmadı"

    @admin.display(description="30 gün tahmini")
    def projection_text(self, obj):
        """Linksterr'ın bugünkü hızla 30 günlük ortalama tahmini (müşteri panelinde de görünür)."""
        p = obj.projection
        if not p:
            return "-"
        unit = "abone" if obj.platform == "youtube" else "takipçi"
        return f"~{p['new_followers']:,} {unit} ({p['low']:,}–{p['high']:,}) · günde ~{p['per_day']:.0f}".replace(",", ".")

    @admin.display(description="Yenileme / bitiş", ordering="current_period_end")
    def renews(self, obj):
        if not obj.current_period_end or obj.status == "canceled":
            return "-"
        return f"{'Biter' if obj.cancel_at_period_end else 'Yenilenir'} {obj.current_period_end:%d.%m.%Y}"


@admin.register(FollowerOrder)
class FollowerOrderAdmin(admin.ModelAdmin):
    list_display = ("pk", "handle", "platform", "followers", "amount", "status", "email", "created_at")
    list_filter = ("status", "platform")
    search_fields = ("handle", "email")


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("user", "site", "email_verified", "lang", "created_at", "panel")
    list_filter = ("site", "email_verified", "lang")
    search_fields = ("user__email",)
    raw_id_fields = ("user",)
    readonly_fields = ("site", "panel")

    @admin.display(description="Müşteri paneli")
    def panel(self, obj):
        return _panel_link(obj.site, obj.user_id, obj.lang)


@admin.register(StripeEvent)
class StripeEventAdmin(admin.ModelAdmin):
    list_display = ("type", "event_id", "created_at")
    list_filter = ("type",)
    search_fields = ("event_id",)


class DisputeSite(admin.SimpleListFilter):
    """Django's own filter would list the sites with AgencySubscription.objects, and that is this site alone."""
    title, parameter_name = "Site", "site"

    def lookups(self, request, model_admin):
        return [(s, s) for s in AgencySubscription.every_site.order_by("site").values_list("site", flat=True).distinct()]

    def queryset(self, request, queryset):
        return queryset.filter(subscription__site=self.value()) if self.value() else queryset


@admin.register(Dispute)
class DisputeAdmin(admin.ModelAdmin):
    list_display = ("dispute_id", "site", "subscription", "amount", "reason", "status", "due_by", "evidence_staged", "created_at")
    list_filter = (DisputeSite, "status", "reason", "evidence_staged")
    search_fields = ("dispute_id", "subscription__handle", "subscription__email")
    readonly_fields = [f.name for f in Dispute._meta.fields]
    list_select_related = ("subscription",)

    @admin.display(description="Site", ordering="subscription__site")
    def site(self, obj):
        return obj.subscription.site


@admin.register(AccountActivity)
class AccountActivityAdmin(admin.ModelAdmin):
    list_display = ("user", "site", "what", "ip", "at")
    list_filter = ("site", "kind")
    search_fields = ("user__email", "ip")
    fields = readonly_fields = ("user", "site", "what", "ip", "user_agent", "at")

    @admin.display(description="Ne", ordering="kind")
    def what(self, obj):
        return "Ödeme sayfası" if obj.kind == gate.KIND else obj.get_kind_display()
