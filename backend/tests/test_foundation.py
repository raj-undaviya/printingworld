from types import SimpleNamespace
from unittest.mock import patch

import pytest
from bson import ObjectId
from rest_framework.exceptions import PermissionDenied

from apps.identity.constants import ALL_PERMISSION_CODES, DEFAULT_ROLES
from apps.identity.management.commands.init_foundation import MODELS, definitions
from apps.identity.models import User
from common.scope import require_organization


def test_definitions():
    assert len(DEFAULT_ROLES) == 6
    for role in DEFAULT_ROLES:
        assert set(role["permission_codes"]) <= set(ALL_PERMISSION_CODES)
    for model in MODELS:
        for field in model._meta.local_fields:
            if field.unique and not field.primary_key:
                assert definitions(model)[((field.column, 1),)][1]


@pytest.mark.parametrize("kind", ["customer", "staff"])
def test_isolation(kind):
    org = str(ObjectId())
    user = User(user_type=kind, organization_id=org, is_superuser=True)
    with pytest.raises(PermissionDenied):
        require_organization(user, str(ObjectId()))
    if kind == "staff":
        require_organization(user, org)
    else:
        with pytest.raises(PermissionDenied):
            require_organization(user, org)


def test_health_failure(client, caplog):
    db = SimpleNamespace(settings_dict={"HOST": True, "NAME": "test"})

    def fail():
        raise RuntimeError("private-diagnostic")

    db.ensure_connection = fail
    with patch("common.mongodb.connections", {"default": db}):
        response = client.get("/api/v1/health/")
    assert response.status_code == 503
    assert response.json()["database"] == {"connected": False}
    assert "private-diagnostic" not in caplog.text


def test_anonymous(client):
    for path in ("auth/me", "branches", "organizations", "users"):
        assert client.get(f"/api/v1/{path}/").status_code == 401
    for path in ("login", "refresh", "password-reset", "password-reset/confirm"):
        assert client.post(f"/api/v1/auth/{path}/", {}).status_code == 400
