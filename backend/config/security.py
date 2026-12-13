"""Fail closed on deployment mistakes without including configuration in errors."""

import os
import ssl
import sys
from urllib.parse import parse_qsl, urlsplit

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


def signing_keys(django_key, jwt_key):
    for value in (django_key, jwt_key):
        if (
            len(value.strip()) < 50
            or len(set(value)) < 10
            or value.lower().startswith(
                ("replace", "dev-insecure", "django-insecure", "change-me")
            )
        ):
            raise ImproperlyConfigured("Provision two strong production signing keys.")
    if django_key == jwt_key:
        raise ImproperlyConfigured("Production signing keys must be distinct.")


def check_uri(uri, database, *, local_test=False):
    try:
        parsed = urlsplit(uri)
        options = {k.lower(): v.lower() for k, v in parse_qsl(parsed.query)}
        local = (
            local_test and parsed.hostname == "127.0.0.1" and "," not in parsed.netloc
        )
        valid = (
            parsed.scheme in {"mongodb", "mongodb+srv"}
            and parsed.username
            and parsed.hostname
            and parsed.path in ("", "/", "/" + database)
            and (
                local or parsed.scheme == "mongodb+srv" or options.get("tls") == "true"
            )
            and not any(
                k in {"tls", "ssl"}
                and v != "true"
                or k.startswith(("tlsallow", "tlsinsecure"))
                for k, v in options.items()
            )
        )
    except ValueError:
        valid = False
    if not valid:
        raise ImproperlyConfigured("Check database target, authentication and TLS.")


def add_dev_grant_option(parser):
    parser.add_argument(
        "--allow-dev-atlas-grant",
        action="store_true",
        help="Accept the owner-approved broad grant for printingworld_dev only.",
    )


def check_roles(db, *, allow_dev_atlas_grant=False):
    """Return True only when the temporary, explicitly requested exception was used."""
    if allow_dev_atlas_grant:
        cfg = settings.DATABASES["default"]
        if not (
            settings.SETTINGS_MODULE
            == os.getenv("DJANGO_SETTINGS_MODULE")
            == "config.settings.dev"
            and cfg["ENGINE"] == "django_mongodb_backend"
            and db.name
            == cfg["NAME"]
            == os.getenv("MONGODB_DATABASE")
            == "printingworld_dev"
            and cfg["HOST"] == os.getenv("MONGODB_URI")
            and cfg["HOST"].startswith("mongodb+srv://")
        ):
            raise ImproperlyConfigured(
                "Development exception is unavailable for this target."
            )
        check_uri(cfg["HOST"], db.name)
        # Inspect the active PyMongo TLS context as well as the URI. Fail closed
        # if the driver cannot establish verified TLS or transaction support.
        tls = getattr(db.client.options.pool_options, "_ssl_context", None)
        hello = db.client.admin.command("hello")
        if (
            not tls
            or tls.verify_mode != ssl.CERT_REQUIRED
            or not tls.check_hostname
            or not hello.get("setName")
            or hello.get("logicalSessionTimeoutMinutes") is None
        ):
            raise ImproperlyConfigured(
                "Verified TLS and replica-set sessions required."
            )
    auth = db.client.admin.command("connectionStatus")["authInfo"]
    roles = auth["authenticatedUserRoles"]
    if roles and all(r["db"] == db.name and r["role"] == "readWrite" for r in roles):
        return False
    if (
        allow_dev_atlas_grant
        and len(roles) == 1
        and roles[0]["db"] == "admin"
        and roles[0]["role"] in {"readWriteAnyDatabase", "atlasAdmin"}
        and len(auth["authenticatedUsers"]) == 1
    ):
        print(
            "WARNING: Owner-approved broad Atlas grant active for printingworld_dev only.",
            file=sys.stderr,
        )
        return True
    raise ImproperlyConfigured("Require only readWrite on the selected database.")
