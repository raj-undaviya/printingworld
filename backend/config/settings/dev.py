"""Development settings for PrintingWorld ERP."""

import os

from .base import *  # noqa: F403

DEBUG = os.getenv("DJANGO_DEBUG", "True").lower() in ("true", "1", "yes")
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,backend")  # noqa: F405

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
