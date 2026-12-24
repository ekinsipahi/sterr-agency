import json
import time
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone

from . import bots, recorder, report
from .models import CrawlHit

GOOGLE = ("Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) AppleWebKit/537.36 (KHTML, like Gecko) "
          "Chrome/141.0.0.0 Mobile Safari/537.36 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)")
DESKTOP = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
PERSON = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
GOOGLE_IP = "66.249.66.1"
FAKE_IP = "203.0.113.9"


def hit(path="/buy-proxies", status=200, ua=GOOGLE, ip=GOOGLE_IP, **more):
    return {"p": path, "s": status, "ua": ua, "ip": ip, "ms": 120, "c": "text/html; charset=utf-8", "x": False, "t": time.time(), **more}


class Base(TestCase):
    def setUp(self):
        cache.clear()
        recorder._buffer.clear()

    def visit(self, path, ua=GOOGLE, ip=GOOGLE_IP, **headers):
        return self.client.get(path, HTTP_USER_AGENT=ua, HTTP_X_FORWARDED_FOR=f"{ip}, 10.0.0.1", **headers)

    def report(self, hits, site="ipsterr", **headers):
        return self.client.post("/api/crawl/", data=json.dumps({"site": site, "hits": hits}), content_type="text/plain", **headers)


class BotTests(Base):
    def test_which_bot(self):
        for agent, expected in (
            (GOOGLE, ("googlebot-mobile", "google")), (DESKTOP, ("googlebot-desktop", "google")),
            ("Googlebot-Image/1.0", ("googlebot-image", "google")),
            ("Mozilla/5.0 (compatible; Google-InspectionTool/1.0;)", ("google-inspection", "google")),
            ("GoogleOther", ("google-other", "google")),
            ("AdsBot-Google (+http://www.google.com/adsbot.html)", ("google-ads", "google")),
            ("Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)", ("bingbot", "bing")),
            ("Mozilla/5.0 (compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)", ("oai-searchbot", "ai")),
            ("Mozilla/5.0 (compatible; ChatGPT-User/1.0; +https://openai.com/bot)", ("chatgpt-user", "ai")),
            ("Mozilla/5.0 (compatible; YandexBot/3.0; +http://yandex.com/bots)", ("yandex", "yandex")),
            (PERSON, None), ("Mozilla/5.0 (compatible; AhrefsBot/7.0; +http://ahrefs.com/robot/)", None), ("", None)):
            self.assertEqual(bots.classify(agent), expected, agent)

    def test_ip_check(self):
        self.assertEqual(bots.verify("google", GOOGLE_IP), "y")
        self.assertEqual(bots.verify("google", "2001:4860:4801:10::1"), "y")
        self.assertEqual(bots.verify("google", FAKE_IP), "n")
        self.assertEqual(bots.verify("bing", "157.55.39.10"), "y")
        self.assertEqual(bots.verify("google", "172.64.0.10"), "-")     # Cloudflare's: the real IP is unknown
        self.assertEqual(bots.verify("ai", FAKE_IP), "-")
        self.assertEqual(bots.verify("google", "not an ip"), "-")


class OwnSiteTests(Base):
    def test_googlebot_is_counted_and_people_are_not(self):
        self.visit("/paketler/")
        self.visit("/paketler/")
        self.visit("/paketler/", ua=PERSON)
        self.assertEqual(recorder.flush(), 2)
        row = CrawlHit.objects.get()
        self.assertEqual((row.site, row.bot, row.group, row.verified, row.status, row.kind, row.path, row.closed, row.hits),
                         ("sterragency", "googlebot-mobile", "google", "y", 200, "page", "/paketler/", False, 2))

    def test_closed_pages_redirects_and_missing_pages_are_told_apart(self):
        from apps.core import google

        from apps.core.testing import closing

        closed = next(path for path in sorted(google._closed_paths()) if path.startswith("/") and "/calismalarimiz/" not in path)
        with closing():     # the rule of 2026-12-22 switched on: the page tells Googlebot to stay away
            self.visit(closed)
        self.visit("/no-such-page/")
        self.visit("/robots.txt")
        recorder.flush()
        self.assertEqual(sorted(CrawlHit.objects.values_list("path", "status", "kind", "closed")),
                         sorted([(closed, 200, "page", True), ("/no-such-page/", 404, "page", False), ("/robots.txt", 200, "file", False)]))

    def test_the_www_name_is_not_the_page(self):
        self.visit("/paketler/", HTTP_HOST="www.sterragency.com")
        recorder.flush()
        self.assertEqual(list(CrawlHit.objects.values_list("path", "status")), [("//www.sterragency.com/paketler/", 301)])

    def test_cloudflare_names_the_visitor(self):
        self.visit("/", ip=GOOGLE_IP, HTTP_CF_CONNECTING_IP=FAKE_IP)
        recorder.flush()
        self.assertEqual(CrawlHit.objects.get().verified, "n")

    def test_test_agent_is_answered_and_not_stored(self):
        with self.settings(RELEASE="a1b2c3d"):
            answer = self.visit("/", ua="crawl-log-test")
        self.assertEqual(answer["X-Crawl-Log"], "on; ip from x-forwarded-for; release a1b2c3d")
        self.assertEqual(recorder.flush(), 0)
        self.assertNotIn("X-Crawl-Log", self.visit("/", ua=PERSON))

    @override_settings(CRAWL_LOG="off")
    def test_local_runs_store_nothing(self):
        self.visit("/")
        self.assertEqual(recorder.flush(), 0)

    def test_a_broken_log_never_breaks_a_page(self):
        with patch.object(recorder, "add", side_effect=RuntimeError("boom")), self.assertLogs("apps.crawl", "ERROR"):
            self.assertEqual(self.visit("/").status_code, 200)


class RecorderTests(Base):
    def add(self, path, **more):
        return recorder.add("ipsterr", **{"path": path, "status": 200, "user_agent": GOOGLE, "ip": GOOGLE_IP, "ms": 100, "content_type": "text/html", **more})

    def test_same_address_is_one_row(self):
        for ms in (100, 60):
            self.add("/a", ms=ms)
        recorder.flush()
        self.add("/a", ms=20)
        recorder.flush()
        row = CrawlHit.objects.get()
        self.assertEqual((row.hits, row.ms_total), (3, 180))
        self.assertLessEqual(row.first_seen, row.last_seen)

    def test_static_files_are_one_row_per_folder(self):
        self.add("/_nuxt/a.js", content_type="text/javascript")
        self.add("/_nuxt/b.css", content_type="text/css")
        recorder.flush()
        self.assertEqual(list(CrawlHit.objects.values_list("path", "kind", "hits")), [("/_nuxt/*", "static", 2)])

    def test_a_flood_of_addresses_shares_one_row(self):
        with patch.object(recorder, "ROWS_PER_DAY", 2):
            for path in ("/a", "/b"):
                self.add(path)
            recorder.flush()
            for path in ("/a", "/c", "/d"):
                self.add(path)
            recorder.flush()
        self.assertEqual(dict(CrawlHit.objects.values_list("path", "hits")), {"/a": 2, "/b": 1, recorder.REST: 2})

    def test_other_bots_do_not_use_up_googles_rows(self):
        other = {"user_agent": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)", "ip": ""}
        with patch.object(recorder, "ROWS_OTHERS", 2):
            for path in ("/x", "/y"):
                self.add(path, **other)
            recorder.flush()
            self.add("/z", **other)
            self.add("/a")
            recorder.flush()
        self.assertEqual(set(CrawlHit.objects.filter(bot__startswith="bing").values_list("path", flat=True)), {"/x", "/y", recorder.REST})
        self.assertTrue(CrawlHit.objects.filter(path="/a", group="google").exists())

    def test_private_links_are_not_kept(self):
        for path in ("/account/verify/abc:def/", "/account/password/MQ/abc-def/", "/tr/reset-password?uid=MQ&token=abc",
                     "//www.ipsterr.com/reset-password?uid=MQ&token=abc", "/growth/success/?session_id=cs_1", "/accounting-agency/"):
            self.add(path)
        recorder.flush()
        self.assertEqual(set(CrawlHit.objects.values_list("path", flat=True)),
                         {"/account/*", "/tr/reset-password/*", "//www.ipsterr.com/reset-password/*", "/growth/*", "/accounting-agency/"})

    def test_an_address_the_database_refuses_is_dropped(self):
        for path in ("/\x00", "/\ud800"):
            self.assertFalse(self.add(path))

    def test_old_rows_go(self):
        self.add("/a")
        recorder.flush()
        CrawlHit.objects.update(day=timezone.localdate() - timedelta(days=recorder.KEEP_DAYS + 1))
        recorder._cleaned_on = None
        self.add("/b")
        recorder.flush()
        self.assertEqual(list(CrawlHit.objects.values_list("path", flat=True)), ["/b"])

    def test_a_database_problem_is_only_logged(self):
        self.add("/a")
        with patch.object(recorder, "_write", side_effect=RuntimeError("away")), self.assertLogs("apps.crawl", "ERROR"):
            self.assertEqual(recorder.flush(), 0)


class IntakeTests(Base):
    def test_the_other_sites_report_their_visits(self):
        answer = self.report([hit(), hit(ms=80), hit("/zh/locations/japan", x=True), hit("/old", 410)])
        self.assertEqual((answer.status_code, answer.json()), (200, {"ok": True, "n": 4}))
        self.report([hit()], site="proxysterr")
        self.report([hit("/buy-rotating-proxies")], site="maskaproxy")
        recorder.flush()
        self.assertEqual(sorted(CrawlHit.objects.values_list("site", "path", "status", "closed", "hits", "ms_total")), [
            ("ipsterr", "/buy-proxies", 200, False, 2, 200), ("ipsterr", "/old", 410, False, 1, 120),
            ("ipsterr", "/zh/locations/japan", 200, True, 1, 120), ("maskaproxy", "/buy-rotating-proxies", 200, False, 1, 120),
            ("proxysterr", "/buy-proxies", 200, False, 1, 120)])
        self.assertEqual(set(report.SITEMAPS) | {"sterragency"}, {site for site, _ in CrawlHit.SITES})

    def test_the_ip_is_checked_and_not_stored(self):
        self.report([hit(), hit(ip=FAKE_IP)])
        recorder.flush()
        self.assertEqual(sorted(CrawlHit.objects.values_list("verified", flat=True)), ["n", "y"])
        self.assertFalse([field.name for field in CrawlHit._meta.fields if "ip" in field.name.split("_")])

    def test_nonsense_is_refused(self):
        self.assertEqual(self.report([hit()], site="sterragency").status_code, 400)
        self.assertEqual(self.report([hit()], site="other").status_code, 400)
        self.assertEqual(self.report([hit()] * 51).status_code, 400)
        self.assertEqual(self.report([hit("/" + "a" * 70000)]).status_code, 413)
        self.assertEqual(self.client.post("/api/crawl/", data="{", content_type="text/plain").status_code, 400)
        self.assertEqual(self.client.post("/api/crawl/", data="[]", content_type="text/plain").status_code, 400)
        self.assertEqual(self.client.get("/api/crawl/").status_code, 405)
        answer = self.report([hit("no-slash"), hit(status=999), hit(status="x"), hit(ua=PERSON), "text", {}, hit("/" + "u" * 500), hit("/late", t="x")])
        self.assertEqual(answer.json()["n"], 2)
        recorder.flush()
        self.assertEqual(sorted(len(path) for path in CrawlHit.objects.values_list("path", flat=True)), [5, 300])

    def test_too_many_calls_are_refused(self):
        with patch("apps.crawl.views.CALLS_PER_MINUTE", 2):
            self.assertEqual([self.report([hit()]).status_code for _ in range(3)], [200, 200, 429])

    @override_settings(CRAWL_KEY="secret")
    def test_with_a_key_only_the_sites_can_report(self):
        self.assertEqual(self.report([hit()]).status_code, 403)
        self.assertEqual(self.report([hit()], HTTP_X_CRAWL_KEY="wrong").status_code, 403)
        self.assertEqual(self.report([hit()], HTTP_X_CRAWL_KEY="secret").status_code, 200)

    def test_test_agent_shows_that_the_way_works(self):
        answer = self.report([hit(ua="crawl-log-test", ip=FAKE_IP, x=True)])
        self.assertEqual(answer.json(), {"ok": True, "n": 0, "test": [{"ip": "yes", "google": "n", "closed": True}]})
        self.assertEqual(recorder.flush(), 0)


@patch.object(report, "open_pages", return_value=["/", "/buy-proxies", "/pricing"])
class ReportTests(Base):
    def fill(self):
        self.report([hit(), hit(), hit("/pricing", ua=DESKTOP), hit("/ru/x", x=True), hit("/moved", 301), hit("/gone", 410), hit("/broken", 500),
                     hit("/login"), hit("/fake", ip=FAKE_IP), hit("/robots.txt", c="text/plain"),
                     hit("/", ua="Mozilla/5.0 (compatible; bingbot/2.0)", ip="157.55.39.10")])
        self.report([hit("/other-site")], site="proxysterr")
        recorder.flush()

    def test_where_the_requests_went(self, _):
        self.fill()
        data = report.build("ipsterr", 7)
        self.assertEqual({state["key"]: state["n"] for state in data["states"]}, {"open": 3, "closed": 1, "moved": 1, "gone": 1, "error": 1, "other": 1})
        self.assertEqual((data["pages"], data["total"], data["different"]), (8, 9, 7))      # without Bing and the fake one
        self.assertEqual((data["open_share"], data["wasted_share"], data["average_ms"]), (38, 38, 120))
        self.assertEqual([(row["name"], row["fake"]) for row in data["others"]], [("Bing", False), ("Googlebot (mobil)", True)])
        self.assertEqual([day["n"] for day in data["calendar"]], [0] * 6 + [9])

    def test_pages_googlebot_has_not_seen_come_first(self, _):
        self.fill()
        data = report.build("ipsterr", 7)
        self.assertEqual([(page["path"], page["n"]) for page in data["watched"]][0], ("/", 0))      # only Bing was there
        self.assertEqual({page["path"]: page["n"] for page in data["watched"]}, {"/": 0, "/buy-proxies": 2, "/pricing": 1})
        self.assertEqual(data["looked_at"], 2)

    def test_the_page_in_the_admin(self, pages):
        self.fill()
        self.assertEqual(self.client.get("/admin/crawl/crawlreport/", HTTP_USER_AGENT=PERSON).status_code, 302)
        self.client.force_login(get_user_model().objects.create_superuser("owner", "a@example.com", "pw"))
        for days in (1, 7, 28, 90):
            answer = self.client.get(f"/admin/crawl/crawlreport/?site=ipsterr&days={days}", HTTP_USER_AGENT=PERSON)
            self.assertContains(answer, "henüz bakmadı", count=1)
            self.assertContains(answer, "/buy-proxies")
            self.assertNotContains(answer, "/other-site")
        self.assertContains(self.client.get("/admin/crawl/crawlreport/?site=x&days=x", HTTP_USER_AGENT=PERSON), "sterragency.com için henüz kayıt yok")
        self.assertContains(self.client.get("/admin/crawl/crawlhit/", HTTP_USER_AGENT=PERSON), "/other-site")
        self.assertEqual(self.client.get("/admin/crawl/crawlhit/add/", HTTP_USER_AGENT=PERSON).status_code, 403)
        pages.return_value = None
        self.assertContains(self.client.get("/admin/crawl/crawlreport/?site=ipsterr", HTTP_USER_AGENT=PERSON), "site haritası şu an okunamadı")


class PageListTests(Base):
    def test_sitemap(self):
        xml = (b'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://ipsterr.com/</loc></url>'
               b"<url><loc> https://ipsterr.com/buy-proxies </loc></url><url><loc>https://ipsterr.com/buy-proxies</loc></url></urlset>")
        self.assertEqual(report.sitemap_paths(xml), ["/", "/buy-proxies"])
        with patch("urllib.request.urlopen", side_effect=OSError("away")), self.assertLogs("apps.crawl", "WARNING"):
            self.assertIsNone(report.open_pages("ipsterr"))
        with patch.object(report, "_fetch", return_value=xml):
            self.assertEqual(report.open_pages("ipsterr"), ["/", "/buy-proxies"])

    def test_a_sitemap_index_leads_to_its_first_list(self):
        site = "https://proxysterr.com"
        namespace = 'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
        files = {f"{site}/sitemap.xml": f"<sitemapindex {namespace}><sitemap><loc> {site}/sitemap-main.xml </loc></sitemap>"
                                        f"<sitemap><loc>{site}/sitemap-more.xml</loc></sitemap></sitemapindex>",
                 f"{site}/sitemap-main.xml": f"<urlset {namespace}><url><loc>{site}/</loc></url><url><loc>{site}/pricing</loc></url></urlset>"}
        with patch.object(report, "_fetch", side_effect=files.__getitem__):
            self.assertEqual(report.open_pages("proxysterr"), ["/", "/pricing"])

    def test_own_pages_are_the_ones_google_gets(self):
        from apps.core import google

        paths = report.open_pages("sterragency")
        self.assertIn("/", paths)
        self.assertGreater(len(paths), 80)
        self.assertEqual([path for path in paths if google.closed(path)], [])

    def test_section_names(self):
        for path, name in (("/", "/"), ("/pricing", "/pricing"), ("/locations/japan", "/locations/…"), ("/ru/locations/japan", "/ru/locations/…"),
                           ("/zh-TW/pricing?x=1", "/zh-TW/pricing"), ("/tr", "/tr")):
            self.assertEqual(report.section_of(path), name, path)
