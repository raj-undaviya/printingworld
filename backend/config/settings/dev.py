"""Development settings for PrintingWorld ERP."""

import os

from .base import *
from .base import CACHES, env_list

DEBUG = os.getenv("DJANGO_DEBUG", "True").lower() in ("true", "1", "yes")
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,backend")

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Development may run without a broker. Production uses shared Redis.
CACHES["auth_limits"] = {
    "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    "LOCATION": "pw-dev-auth",
}
