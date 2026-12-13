"""Production settings for PrintingWorld ERP."""

import os

from django.core.exceptions import ImproperlyConfigured

from config.security import check_uri, signing_keys

from .base import *
from .base import ALLOWED_HOSTS, CACHES, MONGODB_DATABASE, MONGODB_URI, REDIS_URL

DEBUG = False

signing_keys(os.getenv("DJANGO_SECRET_KEY", ""), os.getenv("JWT_SIGNING_KEY", ""))
if not os.getenv("MONGODB_DATABASE") or MONGODB_DATABASE in {
    # "printingworld_dev",
    "printingworld_test",
}:
    raise ImproperlyConfigured("Set an explicit production database.")
check_uri(MONGODB_URI, MONGODB_DATABASE)
if not os.getenv("REDIS_URL") or not REDIS_URL.startswith(("redis://", "rediss://")):
    raise ImproperlyConfigured("Production requires a shared Redis cache.")
CACHES["default"]["OPTIONS"]["IGNORE_EXCEPTIONS"] = False
if not os.getenv("DJANGO_ALLOWED_HOSTS") or "*" in ALLOWED_HOSTS or not ALLOWED_HOSTS:
    raise ImproperlyConfigured("Configure explicit production hosts.")

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = os.getenv("SECURE_SSL_REDIRECT", "True").lower() in (
    "true",
    "1",
    "yes",
)
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
