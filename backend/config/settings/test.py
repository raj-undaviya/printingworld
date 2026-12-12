"""Test settings for PrintingWorld ERP."""

import os

from .base import *  # noqa: F403

DEBUG = False
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "test-secret-key-for-ci-and-local-tests-only")
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]

# Allow overriding test database name while keeping MongoDB as the sole database
MONGODB_DATABASE = os.getenv("MONGODB_TEST_DATABASE", os.getenv("MONGODB_DATABASE", "printingworld_test"))
DATABASES["default"]["NAME"] = MONGODB_DATABASE  # noqa: F405

# Fast password hasher during tests
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "printingworld-test-cache",
    }
}

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
