from django.db import models


class CrawlHit(models.Model):
    """How often a crawler asked for an address: one row per site, day, bot, IP check, status code and path.
    The IP is only used for the check and never stored. Rows older than recorder.KEEP_DAYS are deleted."""

    SITES = [("sterragency", "sterragency.com"), ("ipsterr", "ipsterr.com"), ("proxysterr", "proxysterr.com"), ("maskaproxy", "maskaproxy.com")]
    GROUPS = [("google", "Google"), ("bing", "Bing"), ("ai", "Yapay zeka"), ("yandex", "Yandex"), ("other", "Diğer")]
    VERIFIED = [("y", "Gerçek (IP doğrulandı)"), ("n", "Sahte (IP tutmuyor)"), ("-", "Kontrol edilemedi")]
    KINDS = [("page", "Sayfa"), ("file", "robots / site haritası"), ("static", "Stil, kod, görsel"), ("other", "Diğer")]

    site = models.CharField("Site", max_length=12, choices=SITES)
    day = models.DateField("Gün")
    bot = models.CharField("Bot", max_length=24)
    group = models.CharField("Grup", max_length=8, choices=GROUPS)
    verified = models.CharField("Doğrulama", max_length=1, choices=VERIFIED, default="-")
    status = models.PositiveSmallIntegerField("Yanıt kodu")
    kind = models.CharField("Tür", max_length=8, choices=KINDS, default="page")
    path = models.CharField("Adres", max_length=300)
    closed = models.BooleanField("Google'a kapalı", default=False)
    hits = models.PositiveIntegerField("Kaç kez", default=0)
    ms_total = models.PositiveBigIntegerField("Toplam süre (ms)", default=0)
    first_seen = models.DateTimeField("İlk")
    last_seen = models.DateTimeField("Son")

    class Meta:
        verbose_name = "Bot isteği"
        verbose_name_plural = "Bot istekleri (tek tek)"
        ordering = ["-day", "-hits"]
        constraints = [models.UniqueConstraint(fields=["site", "day", "bot", "verified", "status", "path"], name="crawlhit_once")]
        indexes = [models.Index(fields=["site", "group", "day"], name="crawlhit_site_group_day")]

    def __str__(self):
        return f"{self.site} {self.day} {self.bot} {self.status} {self.path} ×{self.hits}"


class CrawlReport(CrawlHit):
    """The same rows as one page: what Google looked at, what it wasted, which open pages it has not seen yet."""

    class Meta:
        proxy = True
        verbose_name = "Googlebot raporu"
        verbose_name_plural = "Googlebot raporu"
