import secrets
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from django.core.exceptions import ImproperlyConfigured
from rest_framework.test import APIClient

from common.throttling import AuthThrottle, LimitUnavailable
from config.security import check_uri, signing_keys


def test_signing_keys():
    a, b = secrets.token_urlsafe(64), secrets.token_urlsafe(64)
    signing_keys(a, b)
    for bad in ["", a[:30], "replace-" + a, "x" * 64]:
        with pytest.raises(ImproperlyConfigured):
            signing_keys(bad, b)
        with pytest.raises(ImproperlyConfigured):
            signing_keys(a, bad)
    with pytest.raises(ImproperlyConfigured):
        signing_keys(a, a)


def test_database_guard():
    host = "mongodb://" + "test" + "@127.0.0.1/"
    check_uri(host, "printingworld_test", local_test=True)
    for path in ["printingworld_prod", "?tls=false", "?tls=true&tlsInsecure=true"]:
        with pytest.raises(ImproperlyConfigured):
            check_uri(host + path, "printingworld_test", local_test=True)
    with pytest.raises(ImproperlyConfigured):
        check_uri(host, "printingworld_prod")


@pytest.mark.parametrize(
    "scope,path,field",
    [
        ("LOGIN", "login", "email"),
        ("REFRESH", "refresh", "refresh"),
        ("RECOVERY", "password-reset", "email"),
        ("RESET", "password-reset/confirm", "token"),
    ],
)
def test_window(settings, scope, path, field):
    assert settings.SETTINGS_MODULE == "config.settings.test"
    settings.CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": secrets.token_hex(),
        }
    }
    settings.AUTH_LIMITS = {scope: (3, 1)}
    settings.AUTH_WINDOW_SECONDS = 60
    api = APIClient()

    def send(value, ip="127.0.0.1"):
        return api.post(
            "/api/v1/auth/" + path + "/",
            {field: value},
            format="json",
            REMOTE_ADDR=ip,
            HTTP_X_FORWARDED_FOR=secrets.token_hex(),
        )

    with patch("common.throttling.time.time", return_value=120):
        assert send("invalid").status_code in (400, 401)
        result = send("invalid", "127.0.0.2")
        assert result.status_code == 429 and int(result["Retry-After"]) == 60
        for value in ["second", "third"]:
            assert send(value).status_code in (400, 401)
        assert send("fourth").status_code == 429
    with patch("common.throttling.time.time", return_value=180):
        assert send("invalid").status_code in (400, 401)


def test_limiter_unavailable():
    with patch("common.throttling.caches") as caches:
        caches.__getitem__.return_value.add.side_effect = ConnectionError()
        with pytest.raises(LimitUnavailable):
            AuthThrottle().allow_request(
                SimpleNamespace(META={}), SimpleNamespace(auth_scope="LOGIN")
            )


@pytest.mark.parametrize(
    "role,db_name",
    [
        ("readWriteAnyDatabase", "admin"),
        ("readWrite", "printingworld_dev"),
        ("dbOwner", "printingworld_test"),
    ],
)
def test_broad_or_foreign_role_rejected(role, db_name):
    from unittest.mock import Mock

    from config.security import check_roles

    db = Mock()
    db.name = "printingworld_test"
    db.client.admin.command.return_value = {
        "authInfo": {"authenticatedUserRoles": [{"role": role, "db": db_name}]}
    }
    with pytest.raises(ImproperlyConfigured):
        check_roles(db)


@pytest.mark.parametrize(
    "invalid",
    [
        {"org_code": "  "},
        {"branch_code": "x" * 33},
        {"branch_type": "unknown"},
        {"branch_name": "\n"},
        {"apply": True, "dry_run": True},
    ],
)
def test_setup_validation(invalid):
    from django.core.management.base import CommandError

    from apps.identity.management.commands.setup_printingworld import (
        CONFIRMED,
        validate_options,
    )

    with pytest.raises(CommandError):
        validate_options({**CONFIRMED, "apply": False, "dry_run": False, **invalid})


def test_setup_refuses_production():
    from django.core.management.base import CommandError

    from apps.identity.management.commands import init_foundation

    with (
        patch.object(
            init_foundation, "settings", SETTINGS_MODULE="config.settings.prod"
        ),
        patch.object(init_foundation, "connection") as db,
    ):
        db.settings_dict = {
            "NAME": "printingworld_dev",
            "HOST": "configured",
            "ENGINE": "django_mongodb_backend",
        }
        with pytest.raises(CommandError):
            init_foundation.target_database()
        db.ensure_connection.assert_not_called()


@pytest.mark.parametrize(
    "module,name,secure,replica,ok",
    [
        ("config.settings.dev", "printingworld_dev", True, True, True),
        ("config.settings.prod", "printingworld_dev", True, True, False),
        ("config.settings.test", "printingworld_test", True, True, False),
        ("config.settings.dev", "printingworld_prod", True, True, False),
        ("config.settings.dev", "printingworld_dev", False, True, False),
        ("config.settings.dev", "printingworld_dev", True, False, False),
    ],
)
def test_dev_grant_is_explicit_and_scoped(
    monkeypatch, module, name, secure, replica, ok
):
    import ssl
    from unittest.mock import Mock

    from config import security

    host = "mongodb+srv://" + "test" + "@cluster.invalid/"
    cfg = {"NAME": name, "HOST": host, "ENGINE": "django_mongodb_backend"}
    monkeypatch.setattr(
        security,
        "settings",
        SimpleNamespace(SETTINGS_MODULE=module, DATABASES={"default": cfg}),
    )
    for k, v in {
        "DJANGO_SETTINGS_MODULE": module,
        "MONGODB_DATABASE": name,
        "MONGODB_URI": host,
    }.items():
        monkeypatch.setenv(k, v)
    db = Mock()
    db.name = name
    db.client.options.pool_options._ssl_context = SimpleNamespace(
        verify_mode=ssl.CERT_REQUIRED, check_hostname=secure
    )
    info = {
        "authenticatedUsers": [{}],
        "authenticatedUserRoles": [{"db": "admin", "role": "readWriteAnyDatabase"}],
    }
    db.client.admin.command.side_effect = lambda op: (
        {"authInfo": info}
        if op == "connectionStatus"
        else {
            "setName": "local" if replica else None,
            "logicalSessionTimeoutMinutes": 30,
        }
    )
    with pytest.raises(ImproperlyConfigured):
        security.check_roles(db)
    if ok:
        assert security.check_roles(db, allow_dev_atlas_grant=True)
    else:
        with pytest.raises(ImproperlyConfigured):
            security.check_roles(db, allow_dev_atlas_grant=True)
