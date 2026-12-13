"""Test settings for PrintingWorld ERP."""

import os
import secrets

from django.core.exceptions import ImproperlyConfigured

from config.security import check_uri

from .base import *
from .base import DATABASES, MONGODB_DATABASE, MONGODB_URI, SIMPLE_JWT

DEBUG = False
SECRET_KEY = secrets.token_urlsafe(48)
SIMPLE_JWT = {**SIMPLE_JWT, "SIGNING_KEY": secrets.token_urlsafe(64)}
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]

# Database-free tests never inherit a live connection. The opt-in suite uses
# its own dedicated, explicitly named database and never invokes flush.
_test_name = os.getenv("MONGODB_TEST_DATABASE", "")
if _test_name and (
    _test_name != "printingworld_test" or _test_name == MONGODB_DATABASE
):
    raise ImproperlyConfigured("A separate printingworld_test database is required.")
DATABASES["default"]["HOST"] = ""
if os.getenv("PW_LIVE_TESTS") == "1":
    uri = os.getenv("MONGODB_TEST_URI", "")
    if not _test_name or not uri or uri == MONGODB_URI:
        raise ImproperlyConfigured(
            "Explicit separate test credentials and database required."
        )
    check_uri(uri, _test_name, local_test=True)
    DATABASES["default"]["HOST"] = uri
else:
    DATABASES["default"]["ENGINE"] = "django.db.backends.dummy"
MONGODB_DATABASE = _test_name or "printingworld_test"
DATABASES["default"]["NAME"] = MONGODB_DATABASE


CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "printingworld-test-cache",
    }
}

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
