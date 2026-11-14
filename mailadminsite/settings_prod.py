"""Settings for the container image, from environment variables."""

import os
from pathlib import Path

from mailadminsite.settings import *  # noqa: F403
from mailadminsite.settings import MIDDLEWARE

DEBUG = False
SECRET_KEY = os.environ["SECRET_KEY"]
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "").split(",")
CSRF_TRUSTED_ORIGINS = [f"https://{host}" for host in ALLOWED_HOSTS if host]

DATA_DIR = Path(os.getenv("DATA_DIR", "/data"))
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DATA_DIR / "db.sqlite3",
        # WAL lets gunicorn's workers read while one writes; IMMEDIATE makes a writer
        # wait for the lock up to `timeout` instead of failing mid-transaction.
        "OPTIONS": {
            "init_command": "PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;",
            "transaction_mode": "IMMEDIATE",
            "timeout": 20,
        },
    },
}

# mxapi, which keeps the aliases
DPD_API_URL = os.getenv("DPD_API_URL", "https://mxapi.neuf.no/api")
DPD_API_USERNAME = os.getenv("DPD_API_USERNAME", "mailadminuser")
DPD_API_PASSWORD = os.environ["DPD_API_PASSWORD"]
NEUF_EMAIL_DOMAIN_NAME = os.getenv("NEUF_EMAIL_DOMAIN_NAME", "studentersamfundet.no")

# pacman, searched without a bind DN; users bind as themselves
AUTH_LDAP_U_SERVER_URI = AUTH_LDAP_E_SERVER_URI = os.getenv("LDAP_URL", "ldaps://pacman.neuf.no/")
AUTH_LDAP_U_BIND_DN = AUTH_LDAP_E_BIND_DN = ""
AUTH_LDAP_U_BIND_PASSWORD = AUTH_LDAP_E_BIND_PASSWORD = ""

# whitenoise serves the static files, collected into the image
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    *[m for m in MIDDLEWARE if m != "django.middleware.security.SecurityMiddleware"],
]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

# TLS ends at the host's nginx
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}

# Bugsink speaks Sentry's protocol
if dsn := os.getenv("SENTRY_DSN"):
    import sentry_sdk
    from sentry_sdk.integrations.django import DjangoIntegration

    sentry_sdk.init(
        dsn=dsn,
        environment=os.getenv("SENTRY_ENVIRONMENT", "production"),
        release=os.getenv("SENTRY_RELEASE", "N/A"),
        integrations=[DjangoIntegration()],
        send_default_pii=False,
        traces_sample_rate=0,
        send_client_reports=False,
        auto_session_tracking=False,
    )
