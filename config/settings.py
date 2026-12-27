"""Sterr Agency — Django settings. Every secret/deploy value comes from .env."""
import sys
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(DEBUG=(bool, False))
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("SECRET_KEY", default="dev-insecure-change-me")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env.list(
    "ALLOWED_HOSTS", default=["sterragency.com", "www.sterragency.com", "localhost", "127.0.0.1"]
)
CSRF_TRUSTED_ORIGINS = env.list(
    "CSRF_TRUSTED_ORIGINS", default=["https://sterragency.com", "https://www.sterragency.com"]
)
# Render sets this to the service's *.onrender.com host; allow it so the deploy
# works before the custom domain is attached.
RENDER_EXTERNAL_HOSTNAME = env("RENDER_EXTERNAL_HOSTNAME", default="")
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)
    CSRF_TRUSTED_ORIGINS.append(f"https://{RENDER_EXTERNAL_HOSTNAME}")

# Canonical origin used for canonical URLs, sitemap and OG tags (no trailing slash).
SITE_URL = env("SITE_URL", default="https://sterragency.com").rstrip("/")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "apps.core",
    "apps.leads",
    "apps.works",
    "apps.seo",
    "apps.dental",
    "apps.intl",
    "apps.growth",
    "apps.crawl",
]

MIDDLEWARE = [
    "apps.core.health.HealthCheckMiddleware",
    "apps.crawl.middleware.CrawlLogMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "apps.core.middleware.CanonicalHostMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.core.middleware.GoogleClosedMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.site",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Postgres on Supabase ("Session pooler", Render has no IPv6) from DATABASE_URL, or from
# DB_HOST/DB_PORT/DB_NAME/DB_USER/DB_PASSWORD as on dentaltourism.tr. Otherwise SQLite.
# Tests always run on SQLite so they never create databases on Supabase.
if "test" in sys.argv[1:2]:
    DATABASES = {"default": env.db_url_config(f"sqlite:///{BASE_DIR / 'db.sqlite3'}")}
elif env("DATABASE_URL", default=""):
    DATABASES = {"default": env.db("DATABASE_URL")}
elif env("DB_HOST", default=""):
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("DB_NAME", default="postgres"),
        "USER": env("DB_USER"),
        "PASSWORD": env("DB_PASSWORD"),
        "HOST": env("DB_HOST"),
        "PORT": env("DB_PORT", default="5432"),
    }}
else:
    DATABASES = {"default": env.db_url_config(f"sqlite:///{BASE_DIR / 'db.sqlite3'}")}
DATABASES["default"]["CONN_MAX_AGE"] = env.int("CONN_MAX_AGE", default=60)
if DATABASES["default"]["ENGINE"].endswith("postgresql"):
    # Same as dentaltourism.tr: SSL to Supabase, no extra "SELECT 1" round trip per request.
    DATABASES["default"]["CONN_HEALTH_CHECKS"] = False
    DATABASES["default"].setdefault("OPTIONS", {})["sslmode"] = env("DB_SSLMODE", default="require")

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "tr"
TIME_ZONE = "Europe/Istanbul"
USE_I18N = True
USE_TZ = True
USE_THOUSAND_SEPARATOR = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = env.path("MEDIA_ROOT", default=BASE_DIR / "media")
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
        if not DEBUG
        else "django.contrib.staticfiles.storage.StaticFilesStorage"
    },
}

# Uploaded media on S3-compatible storage (Supabase Storage, R2, S3). Render's own
# disk is wiped on every deploy, so production uploads must live here or on a
# Render persistent disk (MEDIA_ROOT=/var/data/media).
AWS_STORAGE_BUCKET_NAME = env("AWS_STORAGE_BUCKET_NAME", default="")
if AWS_STORAGE_BUCKET_NAME:
    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": AWS_STORAGE_BUCKET_NAME,
            "access_key": env("AWS_ACCESS_KEY_ID"),
            "secret_key": env("AWS_SECRET_ACCESS_KEY"),
            "endpoint_url": env("AWS_S3_ENDPOINT_URL", default=None),
            "region_name": env("AWS_S3_REGION_NAME", default=None),
            # Public URL host+path, e.g. <ref>.supabase.co/storage/v1/object/public/media
            "custom_domain": env("AWS_S3_CUSTOM_DOMAIN", default=None),
            "addressing_style": "path",
            "signature_version": "s3v4",
            "querystring_auth": False,
            "file_overwrite": False,
            "default_acl": None,
        },
    }
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Email (Resend HTTP API) ------------------------------------------------
RESEND_API_KEY = env("RESEND_API_KEY", default="")
if RESEND_API_KEY:
    EMAIL_BACKEND = "apps.leads.resend_backend.ResendEmailBackend"
else:
    # Local dev without a key: print emails to the console.
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="Sterr Agency <noreply@sterragency.com>")
# Who gets the "yeni lead geldi" email. Comma-separated for multiple recipients.
LEAD_NOTIFY_EMAILS = env.list("LEAD_NOTIFY_EMAILS", default=[])
# Influencer package payments always notify these as well (plus LEAD_NOTIFY_EMAILS).
GROWTH_NOTIFY_EMAILS = env.list("GROWTH_NOTIFY_EMAILS", default=["ekinsipahi8@gmail.com"])

# --- Stripe (monthly Instagram / TikTok influencer packages) ----------------------
# Prices live in apps/growth/plan.py. `python manage.py setup_stripe` creates the monthly
# Stripe prices, the customer portal configuration and the webhook endpoint.
STRIPE_SECRET_KEY = env("STRIPE_SECRET_KEY", default="")
STRIPE_PUBLISHABLE_KEY = env("STRIPE_PUBLISHABLE_KEY", default=env("STRIPE_PUBLISH_KEY", default=""))
STRIPE_WEBHOOK_SECRET = env("STRIPE_WEBHOOK_SECRET", default="")
# Off: orders are taken as requests (team email via Resend, English auto-reply).
# On: the order form goes to Stripe Checkout.
GROWTH_PAYMENTS = env.bool("GROWTH_PAYMENTS", default=False)
# A confirmed email before the first payment (keeps card-testing scripts out). Off, a payment page still needs a
# signed-in account; how many pages an account, an address and the whole site can open stands in apps/growth/gate.py.
GROWTH_VERIFY_EMAIL = env.bool("GROWTH_VERIFY_EMAIL", default=True)
# 3-D Secure on every payment page: automatic (Stripe decides), any (whenever the card can) or challenge (the bank always
# asks). Not set: the influencer packages ask for "any", the website plans leave it to Stripe.
STRIPE_3DS = env("STRIPE_3DS", default="").strip().lower()
# Cloudflare Turnstile on the forms (apps/core/turnstile.py): on with both keys, off without them. With DEBUG only
# Cloudflare's public test keys count. Tests set their own.
TURNSTILE_SITE_KEY = "" if "test" in sys.argv[1:2] else env("TURNSTILE_SITE_KEY", default="").strip()
TURNSTILE_SECRET_KEY = "" if "test" in sys.argv[1:2] else env("TURNSTILE_SECRET_KEY", default="").strip()
LOGIN_URL = "growth:login"
# Sign in with Google (Google Cloud → OAuth client, Web application). Authorized redirect URI:
# https://sterragency.com/account/google/complete/
GOOGLE_OAUTH_CLIENT_ID = env("GOOGLE_OAUTH_CLIENT_ID", default="")
GOOGLE_OAUTH_CLIENT_SECRET = env("GOOGLE_OAUTH_CLIENT_SECRET", default="")
# Bearer token for the growth system's API (/growth/api/...). Unset = API off.
GROWTH_API_TOKEN = env("GROWTH_API_TOKEN", default="")
# Linksterr's agency endpoint (GET /user-api/v1/agency/accounts/): the delivery numbers of the
# promoted campaigns behind each package. The same token is set on Linksterr. Unset = no sync.
LINKSTERR_API_URL = env("LINKSTERR_API_URL", default="https://linksterr.com")
# Tests never call Linksterr; the ones about it set their own token.
LINKSTERR_AGENCY_TOKEN = "" if "test" in sys.argv[1:2] else env("LINKSTERR_AGENCY_TOKEN", default="")
# Sites that sell through our Stripe account and keep their packages in our tables: we pass their payments on and give
# their packages to Linksterr (apps/growth/relay.py). They have the token above too. plan_app: how their website plans are
# marked in Stripe. Empty in tests, like the token.
SERVED_SITES = {} if "test" in sys.argv[1:2] else {
    "sterrmarketing.com": {"url": "https://sterrmarketing.com", "plan_app": "sterrmarketing-plan", "name": "Sterr Marketing"},
}

# --- Languages of everything except the follower pages ------------------------
# The agency pages (home, services, industries, guides, about), the dental tourism pages and the
# creators hub are public in Turkish, the main site, and in these languages. In every other
# language their URLs redirect to the English page and leave the sitemap, hreflang and menus
# (apps.core.languages.is_public). Only the follower pages (Instagram, TikTok, YouTube) stay in
# every language. Clients are served in Turkish and English only (agency 2026-11-23; dental
# tourism and creators 2026-11-24).
AGENCY_LANGS = env.list("AGENCY_LANGS", default=["en"])

# --- Contact ----------------------------------------------------------------
WHATSAPP_NUMBER = env("WHATSAPP_NUMBER", default="905414487561")
WHATSAPP_DISPLAY = env("WHATSAPP_DISPLAY", default="+90 541 448 75 61")
CONTACT_EMAIL = env("CONTACT_EMAIL", default="hello@sterragency.com")

# --- Analytics (optional) ---------------------------------------------------
# sterragency.com GA4 property. Off in local dev (DEBUG) unless set in .env, so
# test traffic never reaches the live reports.
GA4_ID = env("GA4_ID", default="" if DEBUG else "G-XZTV0GHKJ2")
# GA4 → Admin → Data streams → Measurement Protocol API secrets. Enables server-side
# lead lifecycle events (qualify_lead, close_convert_lead…) from the admin.
GA4_API_SECRET = env("GA4_API_SECRET", default="")
GTM_ID = env("GTM_ID", default="")
META_PIXEL_ID = env("META_PIXEL_ID", default="")
GOOGLE_SITE_VERIFICATION = env("GOOGLE_SITE_VERIFICATION", default="")

# --- Googlebot report (apps.crawl, admin → Googlebot takibi) ------------------
# Crawler visits are counted on the live site only: never in local development, which can be connected to the
# live database. Tests count as well, but write when they say so.
CRAWL_LOG = "manual" if "test" in sys.argv[1:2] else "off" if DEBUG else "on"
# Optional shared key: set the same CRAWL_KEY here and on the Netlify sites of the proxy storefronts, and only
# they can report visits.
CRAWL_KEY = "" if "test" in sys.argv[1:2] else env("CRAWL_KEY", default="")
RELEASE = env("RENDER_GIT_COMMIT", default="")[:7]   # set by Render; the crawl log test answers with it, so we can see which version is live

# Serve uploaded media through Django in production (fine for a small site;
# put media behind nginx/S3 when traffic grows).
SERVE_MEDIA = env.bool("SERVE_MEDIA", default=True)

CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    SECURE_CONTENT_TYPE_NOSNIFF = True

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
