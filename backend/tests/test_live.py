"""Explicit opt-in. Never use Django's flush/drop test lifecycle for Atlas."""

import hashlib
import os
import secrets
from contextlib import contextmanager
from datetime import timedelta

import pytest
from django.core.management import call_command
from django.db import IntegrityError
from django.utils import timezone
from django_mongodb_backend.transaction import atomic
from pymongo.errors import DuplicateKeyError
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from apps.identity.constants import DEFAULT_ROLES
from apps.identity.management.commands.init_foundation import target_database
from apps.identity.models import PasswordResetToken, Role, User
from apps.identity.services import create_password_reset_request, create_user_account
from apps.organizations.models import Branch, Organization

pytestmark = pytest.mark.skipif(
    os.getenv("PW_LIVE_TESTS") != "1", reason="isolated Atlas opt-in"
)


class Rollback(Exception):
    pass


@contextmanager
def isolated():
    tag = secrets.token_hex(6)
    with pytest.raises(Rollback), atomic():
        yield tag
        raise Rollback()
    assert not Organization.objects.filter(code=tag).exists()
    assert not User.objects.filter(email=tag + "@example.invalid").exists()


@pytest.fixture(scope="module", autouse=True)
def live_database(django_db_blocker):
    with django_db_blocker.unblock():
        db = target_database()
        if db.name != "printingworld_test":
            pytest.fail("Expected isolated test database")
        call_command("init_foundation", apply=True)
        if not Role.objects.exists():
            call_command("seed_rbac")
        yield db


def setup_scope(tag):
    org = Organization.objects.create(name="Test", code=tag)
    other = Organization.objects.create(name="Other", code=tag + "x")
    branches = [
        Branch.objects.create(organization=o, code=tag + str(i), name=f"Test {i}")
        for i, o in enumerate([org, org, org, other])
    ]
    return org, other, branches


def identity(role, tag, org, branches, password):
    return create_user_account(
        email=tag + "@example.invalid",
        password=password,
        user_type="customer" if role == "customer" else "staff",
        organization_id=str(org.pk),
        role_codes=[role],
        default_branch_id=str(branches[0].pk) if branches else "",
        branch_access=[{"branch_id": str(b.pk)} for b in branches],
    )


def test_unique():
    with pytest.raises((IntegrityError, DuplicateKeyError)), atomic():
        code = secrets.token_hex(6)
        Organization.objects.create(code=code, name="Test")
        Organization.objects.create(code=code, name="Conflict")


def test_roles_and_scope():
    with isolated() as tag:
        org, other, branches = setup_scope(tag)
        for role in DEFAULT_ROLES:
            code = role["code"]
            user = identity(
                code,
                tag + code,
                org,
                branches[:2] if code != "customer" else [],
                secrets.token_urlsafe(),
            )
            assert User.objects.get(pk=user.pk).get_effective_permissions() == set(
                role["permission_codes"]
            )
            api = APIClient()
            api.force_authenticate(user)
            response = api.get("/api/v1/branches/")
            if code == "customer":
                assert response.status_code == 403
                continue
            assert response.status_code == 200
            assert {b["id"] for b in response.json()["results"]} == {
                str(b.pk) for b in branches[: 3 if code == "admin" else 2]
            }
            assert api.get(f"/api/v1/branches/{branches[-1].pk}/").status_code == 403
            assert api.get(f"/api/v1/organizations/{other.pk}/").status_code == 403
            assert len(api.get("/api/v1/organizations/").json()) == 1
            if code != "admin":
                assert api.get(f"/api/v1/branches/{branches[2].pk}/").status_code == 403


def test_auth():
    with isolated() as tag:
        org, _, branches = setup_scope(tag)
        password = secrets.token_urlsafe()
        user = identity("admin", tag, org, branches[:2], password)
        assert user.check_password(password)
        api = APIClient()
        base = "/api/v1/auth/"

        def login(value):
            return api.post(
                base + "login/", {"email": user.email, "password": value}, format="json"
            )

        assert login(secrets.token_urlsafe()).status_code == 401
        result = login(password)
        assert result.status_code == 200
        pair = result.json()

        def me(token):
            return api.get(
                base + "me/", HTTP_AUTHORIZATION="Bearer " + token
            ).status_code

        assert me(pair["access"]) == 200
        expired = AccessToken.for_user(user)
        expired.set_exp(lifetime=timedelta(seconds=-60))
        assert me(str(expired)) == 401

        def refresh(value):
            return api.post(base + "refresh/", {"refresh": value}, format="json")

        other = identity("sales", tag + "s", org, branches[:1], secrets.token_urlsafe())
        assert (
            api.post(
                base + "logout/",
                {"refresh": pair["refresh"]},
                format="json",
                HTTP_AUTHORIZATION="Bearer " + str(AccessToken.for_user(other)),
            ).status_code
            == 400
        )
        rotated = refresh(pair["refresh"])
        assert rotated.status_code == 200
        assert refresh(pair["refresh"]).status_code == 401
        new = rotated.json()
        assert new["refresh"] != pair["refresh"]
        assert (
            api.post(
                base + "logout/",
                {"refresh": new["refresh"]},
                format="json",
                HTTP_AUTHORIZATION="Bearer " + new["access"],
            ).status_code
            == 200
        )
        assert refresh(new["refresh"]).status_code == 401


def test_recovery():
    with isolated() as tag:
        org, _, _ = setup_scope(tag)
        user = identity("customer", tag, org, [], secrets.token_urlsafe())
        api = APIClient()
        url = "/api/v1/auth/password-reset/"
        assert api.post(url, {"email": "invalid"}).status_code == 400
        response = api.post(url, {"email": user.email})
        assert response.status_code == 200 and set(response.json()) == {"detail"}

        def confirm(raw):
            return api.post(
                url + "confirm/",
                {"token": raw, "new_password": secrets.token_urlsafe()},
            ).status_code

        raw = create_password_reset_request(user.email)
        record = PasswordResetToken.objects.get(
            token_hash=hashlib.sha256(raw.encode()).hexdigest()
        )
        record.expires_at = timezone.now() - timedelta(minutes=1)
        record.save()
        assert confirm(raw) == 400
        fresh = create_password_reset_request(user.email)
        assert confirm(fresh) == 200
        assert confirm(fresh) == 400


@pytest.mark.skipif(
    os.getenv("PW_LIVE_BROWSER") != "1",
    reason="requires production Next build and Chrome",
)
@pytest.mark.parametrize("provisioned", [False, True])
def test_browser(monkeypatch, provisioned):
    import json
    import subprocess
    import time
    from pathlib import Path
    from wsgiref.simple_server import WSGIRequestHandler, make_server

    from django.core.wsgi import get_wsgi_application

    class QuietHandler(WSGIRequestHandler):
        def log_message(self, *args):
            pass

    # Real short-lived access tokens, real rotation. A single WSGI thread keeps
    # all Django calls inside the same rollback-only MongoDB session.
    monkeypatch.setattr(AccessToken, "lifetime", timedelta(seconds=6))
    with (
        isolated() as tag,
        make_server(
            "127.0.0.1", 0, get_wsgi_application(), handler_class=QuietHandler
        ) as server,
    ):
        org, _, branches = setup_scope(tag)
        password = secrets.token_urlsafe()
        payload = {
            role: identity(
                role,
                tag + role,
                org,
                branches[:2] if role != "customer" else [],
                password,
            ).email
            for role in ("admin", "sales", "customer")
        }
        if provisioned:
            call_command("setup_printingworld", apply=True)
            pw_org = Organization.objects.get(code="PW")
            second = Branch.objects.create(
                organization=pw_org, name="Test 1", code=tag + "pw"
            )
            payload["admin"] = provision_admin(tag, password).email
            payload["branch"] = str(second.pk)
        else:
            payload["branch"] = str(branches[1].pk)
        payload["password"] = password
        env = {
            key: os.environ[key]
            for key in ("PATH", "HOME", "TMPDIR")
            if key in os.environ
        }
        env.update(
            NODE_ENV="production",
            PRINTINGWORLD_API_URL=f"http://127.0.0.1:{server.server_port}/api/v1",
        )
        server.timeout = 0.05
        with subprocess.Popen(
            ["node", "tests/live-browser.mjs"],
            cwd=Path(__file__).resolve().parents[2] / "frontend",
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        ) as proc:
            try:
                proc.stdin.write(json.dumps(payload).encode())
                proc.stdin.close()
                end = time.monotonic() + 52
                while proc.poll() is None and time.monotonic() < end:
                    server.handle_request()
                if proc.poll() is None:
                    pytest.fail("Browser time limit")
                if proc.returncode:
                    stage = next(
                        (
                            line
                            for line in proc.stdout.read().decode().splitlines()
                            if line.startswith("Failure stage ")
                        ),
                        "unknown",
                    )
                    print(stage)
                    pytest.fail("Browser assertion failed")
            finally:
                if proc.poll() is None:
                    proc.kill()


def test_setup_twice(monkeypatch):
    with isolated() as tag:
        admin = create_user_account(
            email=tag + "@example.invalid",
            password=secrets.token_urlsafe(),
            role_codes=["admin"],
        )
        monkeypatch.setenv("BOOTSTRAP_ADMIN_EMAIL", admin.email)
        for _ in range(2):
            call_command(
                "setup_printingworld",
                org_code=tag,
                branch_code=tag,
                branch_name="Test",
                branch_type="hq",
                link_existing_admin=True,
                apply=True,
            )
        org = Organization.objects.get(code=tag)
        branch = Branch.objects.get(code=tag)
        user = User.objects.get(pk=admin.pk)
        assert branch.organization_id == org.pk
        assert user.organization_id == str(org.pk)
        assert user.default_branch_id == str(branch.pk)
        assert len(user.branch_access) == 1


def test_durable_transaction(live_database):
    from bson import ObjectId
    from pymongo import MongoClient

    ids = [ObjectId(), ObjectId()]
    codes = [secrets.token_hex(12) for _ in ids]
    records = live_database.organizations
    selector = {"_id": {"$in": ids}, "code": {"$in": codes}}

    def read():
        with (
            MongoClient(
                os.environ["MONGODB_TEST_URI"], serverSelectionTimeoutMS=5000
            ) as client,
            client.start_session() as session,
        ):
            return sorted(
                row["name"]
                for row in client[live_database.name].organizations.find(
                    selector, session=session
                )
            )

    try:
        with atomic():
            for pk, code in zip(ids, codes):
                Organization.objects.create(pk=pk, code=code, name="Created")
            assert read() == []
        assert read() == ["Created"] * 2
        with atomic():
            for pk in ids:
                Organization.objects.filter(pk=pk).update(name="Updated")
        assert read() == ["Updated"] * 2
        with pytest.raises(Rollback), atomic():
            for pk in ids:
                Organization.objects.filter(pk=pk).update(name="Reverted")
            raise Rollback()
        assert read() == ["Updated"] * 2
        with pytest.raises((IntegrityError, DuplicateKeyError)), atomic():
            Organization.objects.filter(pk=ids[0]).update(name="Conflict")
            Organization.objects.filter(pk=ids[1]).update(code=codes[0])
        assert read() == ["Updated"] * 2
    finally:
        records.delete_many(selector)
    assert read() == []


def test_setup_preview():
    with isolated() as tag:
        call_command(
            "setup_printingworld",
            org_code=tag,
            branch_code=tag,
            branch_name="Sample",
            branch_type="hq",
            dry_run=True,
        )
        assert not Branch.objects.filter(code=tag).exists()
        assert not Organization.objects.filter(code=tag).exists()


def test_management_mutations():
    with isolated() as tag:
        org, other, branches = setup_scope(tag)
        admin = identity("admin", tag, org, branches[:1], secrets.token_urlsafe())
        employee = identity(
            "sales", tag + "e", org, branches[:1], secrets.token_urlsafe()
        )
        customer = identity("customer", tag + "c", org, [], secrets.token_urlsafe())
        foreign = identity(
            "sales", tag + "f", other, branches[-1:], secrets.token_urlsafe()
        )
        api = APIClient()

        def send(user, method, path, data, expected):
            api.force_authenticate(user)
            result = getattr(api, method)("/api/v1/" + path + "/", data, format="json")
            assert result.status_code == expected, (
                method,
                path.split("/")[0],
                result.status_code,
            )
            return result

        uid = f"users/{employee.pk}"
        branch = f"branches/{branches[0].pk}"
        for user in [employee, customer]:
            send(user, "patch", uid, {"role_codes": ["admin"]}, 403)
            send(user, "patch", f"branches/{branches[2].pk}", {"name": "Denied"}, 403)
            send(user, "post", "users", {}, 403)
        send(admin, "patch", f"organizations/{org.pk}", {"name": "Updated"}, 200)
        send(admin, "patch", f"organizations/{other.pk}", {"name": "Denied"}, 403)
        send(admin, "patch", f"branches/{branches[-1].pk}", {"name": "Denied"}, 403)
        send(admin, "patch", branch, {"organization_id": str(other.pk)}, 403)
        send(admin, "patch", branch, {"name": "Updated"}, 200)
        payload = {
            "name": "Extra",
            "code": tag + "new",
            "branch_type": "hq",
            "organization_id": str(other.pk),
        }
        send(admin, "post", "branches", payload, 403)
        payload["organization_id"] = str(org.pk)
        send(admin, "post", "branches", payload, 201)
        data = {
            "email": tag + "new@example.invalid",
            "password": secrets.token_urlsafe(),
            "organization_id": str(org.pk),
            "role_codes": ["sales"],
        }
        send(admin, "post", "users", {**data, "role_codes": ["admin"]}, 403)
        send(admin, "post", "users", {**data, "user_type": "customer"}, 403)
        send(admin, "post", "users", {**data, "organization_id": str(other.pk)}, 403)
        send(admin, "post", "users", data, 201)
        send(admin, "patch", uid, {"role_codes": ["accounts"]}, 200)
        send(admin, "patch", uid, {"role_codes": ["admin"]}, 403)
        send(admin, "patch", uid, {"direct_permissions": ["users.update"]}, 403)
        send(admin, "patch", uid, {"organization_id": str(other.pk)}, 403)
        send(admin, "patch", uid, {"default_branch_id": str(branches[-1].pk)}, 403)
        send(admin, "patch", f"users/{admin.pk}", {"role_codes": ["admin"]}, 403)
        send(admin, "patch", f"users/{foreign.pk}/status", {"is_active": False}, 403)
        send(admin, "post", branch + "/members", {"user_id": str(foreign.pk)}, 403)
        send(admin, "post", branch + "/members", {"user_id": str(employee.pk)}, 200)
        send(admin, "patch", uid + "/status", {"is_active": False}, 200)
        assert not User.objects.get(pk=employee.pk).is_active
        assert User.objects.get(pk=foreign.pk).is_active
        send(admin, "delete", uid, {}, 405)
        employee.direct_permissions = ["users.update"]
        send(
            employee,
            "patch",
            f"users/{customer.pk}",
            {"direct_permissions": ["roles.manage"]},
            403,
        )
        platform = create_user_account(
            email=tag + "p@example.invalid",
            password=secrets.token_urlsafe(),
            role_codes=["admin"],
        )
        platform.is_superuser = True
        system = Role.objects.get(code="admin")
        send(platform, "patch", f"roles/{system.pk}", {"is_active": False}, 403)
        send(admin, "post", "roles", {}, 403)
        send(
            platform,
            "post",
            "roles",
            {"name": tag, "code": tag, "permission_codes": ["orders.view"]},
            201,
        )
        role = Role.objects.get(code=tag)
        send(platform, "patch", f"roles/{role.pk}", {"is_active": False}, 200)
        send(
            platform,
            "post",
            "organizations",
            {"name": "Extra", "code": tag + "more"},
            201,
        )


def test_auth_window_reopens(settings):
    from unittest.mock import patch

    assert settings.SETTINGS_MODULE == "config.settings.test"
    settings.CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": secrets.token_hex(),
        }
    }
    settings.AUTH_LIMITS = {"LOGIN": (10, 1), "RECOVERY": (10, 3)}
    settings.AUTH_WINDOW_SECONDS = 60
    with isolated() as tag:
        org, _, branches = setup_scope(tag)
        password = secrets.token_urlsafe()
        actor = identity("sales", tag, org, branches[:1], password)
        api = APIClient()

        def login():
            return api.post(
                "/api/v1/auth/login/", {"email": actor.email, "password": password}
            )

        with patch("common.throttling.time.time", return_value=600):
            assert login().status_code == 200
            assert login().status_code == 429
        with patch("common.throttling.time.time", return_value=660):
            assert login().status_code == 200
        url = "/api/v1/auth/password-reset/"
        assert (
            api.post(url, {"email": actor.email}).json()
            == api.post(url, {"email": tag + "absent@example.invalid"}).json()
        )


def test_additive_recheck(live_database):
    from apps.identity.management.commands.init_foundation import (
        MODELS,
        missing_indexes,
    )

    before = {
        m._meta.db_table: live_database[m._meta.db_table].index_information()
        for m in MODELS
    }
    call_command("init_foundation", apply=True)
    for model in MODELS:
        collection = live_database[model._meta.db_table]
        assert collection.index_information() == before[collection.name]
        assert not list(missing_indexes(collection, model))


def test_confirmed_hq(live_database):
    with isolated() as tag:
        tables = ["organizations", "branches", "users", "audit_logs"]
        from django.db import connection

        def counts():
            return [
                live_database[t].count_documents({}, session=connection.session)
                for t in tables
            ]

        before = counts()
        call_command("setup_printingworld", dry_run=True)
        call_command("setup_printingworld")
        assert counts() == before
        call_command("setup_printingworld", apply=True)
        created = counts()
        assert created == [before[0] + 1, before[1] + 1, before[2], before[3] + 2]
        call_command("setup_printingworld", apply=True)
        assert counts() == created
        org = Organization.objects.get(code="PW")
        branch = Branch.objects.get(code="PW-HQ")
        assert org.name == "PrintingWorld" and org.is_active
        assert org.base_currency == "INR" and org.timezone == "Asia/Kolkata"
        assert not org.legal_name and org.tax_registration is None
        assert branch.organization_id == org.pk and branch.is_default
        assert (branch.name, branch.status, branch.branch_type) == (
            "PrintingWorld HQ",
            "active",
            "hq",
        )
        for record in (org, branch):
            assert (
                record.address.city,
                record.address.state,
                record.address.country,
            ) == ("Surat", "Gujarat", "India")
            assert not (
                record.address.line1 or record.address.postal_code or record.phone
            )
        other = Organization.objects.create(code=tag, name="Other")
        foreign = Branch.objects.create(code=tag, name="Other", organization=other)
        admin = identity("admin", tag, org, [branch], secrets.token_urlsafe())
        assert not admin.is_superuser
        api = APIClient()
        api.force_authenticate(admin)
        assert [o["code"] for o in api.get("/api/v1/organizations/").json()] == ["PW"]
        assert [b["name"] for b in api.get("/api/v1/branches/").json()["results"]] == [
            "PrintingWorld HQ"
        ]
        assert api.get(f"/api/v1/branches/{foreign.pk}/").status_code == 403
        assert api.get(f"/api/v1/organizations/{other.pk}/").status_code == 403


def test_setup_rollback(live_database, monkeypatch):
    from apps.identity.management.commands import setup_printingworld

    tag = secrets.token_hex(8)

    def fail(**kwargs):
        assert Organization.objects.filter(code=tag).exists()
        raise Rollback()

    monkeypatch.setattr(setup_printingworld, "create_branch", fail)
    with pytest.raises(Rollback):
        call_command(
            "setup_printingworld",
            apply=True,
            org_code=tag,
            branch_code=tag,
            branch_name=tag,
        )
    assert not Organization.objects.filter(code=tag).exists()
    assert not Branch.objects.filter(code=tag).exists()


@pytest.mark.parametrize("kind", ["org", "name", "branch"])
def test_setup_conflict(kind):
    from django.core.management.base import CommandError

    with isolated() as tag:
        org = Organization.objects.create(
            code="PW" if kind == "org" else tag,
            name="PrintingWorld" if kind == "name" else "Other",
        )
        if kind == "branch":
            Branch.objects.create(code="PW-HQ", organization=org, name="Other")
        with pytest.raises(CommandError, match="conflict"):
            call_command("setup_printingworld", apply=True)
        assert Organization.objects.get(pk=org.pk).code == org.code


def provision_admin(tag, password):
    from io import StringIO
    from unittest.mock import patch

    email = tag + "@example.invalid"
    hidden = [email, email, "Test", "Operator", password, password]
    output = StringIO()
    with patch(
        "apps.identity.management.commands.provision_pw_admin.private_input",
        side_effect=hidden,
    ):
        call_command("provision_pw_admin", apply=True, stdout=output, stderr=output)
    assert all(field not in output.getvalue() for field in hidden)
    return User.objects.get(email=email)


def test_provision_admin(monkeypatch):
    from unittest.mock import patch

    from django.core.management.base import CommandError

    with isolated() as tag:
        platform = User.objects.create_superuser(
            email=tag + "platform@example.invalid",
            password=secrets.token_urlsafe(),
            role_codes=["admin"],
        )
        baseline = User.objects.filter(pk=platform.pk).values().get()
        with pytest.raises(CommandError, match="Initialize"):
            call_command("provision_pw_admin", apply=True)
        call_command("setup_printingworld", apply=True)
        org = Organization.objects.get(code="PW")
        hq = Branch.objects.get(code="PW-HQ")
        call_command("provision_pw_admin")
        monkeypatch.setenv("BOOTSTRAP_ADMIN_EMAIL", platform.email)
        with pytest.raises(CommandError, match="existing active administrator"):
            call_command("setup_printingworld", apply=True, link_existing_admin=True)
        with (
            patch(
                "apps.identity.management.commands.provision_pw_admin.private_input",
                return_value=platform.email.upper(),
            ),
            pytest.raises(CommandError, match="already in use"),
        ):
            call_command("provision_pw_admin", apply=True)
        secret = secrets.token_urlsafe()
        user = provision_admin(tag, secret)
        assert user.is_active and not user.is_superuser and user.user_type == "staff"
        assert user.role_codes == ["admin"] and not user.direct_permissions
        assert user.organization_id == str(org.pk) and user.default_branch_id == str(
            hq.pk
        )
        (member,) = user.branch_access
        assert (
            member.branch_id,
            member.branch_code,
            member.access_level,
            member.is_default,
        ) == (str(hq.pk), "PW-HQ", "manager", True)
        assert user.check_password(secret)
        with pytest.raises(CommandError, match="already exists"):
            provision_admin(tag + "another", secret)
        assert User.objects.filter(organization_id=str(org.pk)).count() == 1
        assert User.objects.filter(pk=platform.pk).values().get() == baseline

        api = APIClient()
        auth = "/api/v1/auth/"
        login = api.post(
            auth + "login/", {"email": user.email, "password": secret}, format="json"
        )
        assert login.status_code == 200
        api.credentials(HTTP_AUTHORIZATION="Bearer " + login.data["access"])
        assert api.get(auth + "me/").status_code == 200
        assert [o["code"] for o in api.get("/api/v1/organizations/").json()] == ["PW"]
        assert [b["code"] for b in api.get("/api/v1/branches/").json()["results"]] == [
            "PW-HQ"
        ]
        other, _, foreign = setup_scope(tag + "x")
        assert api.get(f"/api/v1/organizations/{other.pk}/").status_code == 403
        assert api.get(f"/api/v1/branches/{foreign[0].pk}/").status_code == 403
        assert api.get("/api/v1/users/").json()["count"] == 1
        assert (
            api.patch(
                f"/api/v1/users/{platform.pk}/status/",
                {"is_active": False},
                format="json",
            ).status_code
            == 403
        )
        assert api.post("/api/v1/roles/", {}, format="json").status_code == 403
        staff = {
            "organization_id": str(org.pk),
            "email": tag + "staff@example.invalid",
            "password": secrets.token_urlsafe(),
            "role_codes": ["sales"],
        }
        assert (
            api.post(
                "/api/v1/users/", {**staff, "role_codes": ["admin"]}, format="json"
            ).status_code
            == 403
        )
        assert (
            api.post(
                "/api/v1/users/",
                {**staff, "direct_permissions": ["roles.manage"]},
                format="json",
            ).status_code
            == 403
        )
        assert api.post("/api/v1/users/", staff, format="json").status_code == 201
        refresh = {"refresh": login.data["refresh"]}
        assert api.post(auth + "logout/", refresh, format="json").status_code == 200
        api.credentials()
        assert api.post(auth + "refresh/", refresh, format="json").status_code == 401
        assert User.objects.filter(pk=platform.pk).values().get() == baseline


def test_dashboard_scope():
    with isolated() as tag:
        org, _, branches = setup_scope(tag)
        admin = identity("admin", tag, org, branches[:1], secrets.token_urlsafe())
        client = APIClient()
        path = "/api/v1/dashboard/"
        params = {"branch": str(branches[0].pk), "start": "2026-12-07", "end": "2026-12-13"}
        assert client.get(path, params).status_code == 401
        client.force_authenticate(user=admin)
        response = client.get(path, params)
        assert response.status_code == 200
        assert "no-store" in response["Cache-Control"]
        assert not response.data["demoAllowed"]
        assert response.data["target"] is None
        assert client.get(path, {**params, "branch": str(branches[3].pk)}).status_code == 403
        assert client.get(path, {**params, "mode": "demo"}).status_code == 403
        assert client.get(path, {**params, "database": "other"}).status_code == 400
        customer = identity("customer", tag + "c", org, [], secrets.token_urlsafe())
        client.force_authenticate(user=customer)
        assert client.get(path, params).status_code == 403


def test_scoped_demo_provider(monkeypatch):
    from common.demo import store
    from common.demo.scenario import generate

    with isolated() as tag:
        call_command("setup_printingworld", apply=True)
        org = Organization.objects.get(code="PW")
        hq = Branch.objects.get(code="PW-HQ")
        other = Branch.objects.create(organization=org, code=tag, name="Other")
        admin = identity("admin", tag, org, [hq], secrets.token_urlsafe())
        client = APIClient()
        client.force_authenticate(user=admin)
        path = "/api/v1/dashboard/"
        params = {"branch": str(hq.pk), "start": "2026-12-07", "end": "2026-12-13", "mode": "demo"}
        # Only the dedicated test process substitutes the Atlas boundary.
        monkeypatch.setattr(store, "enabled", lambda: True)
        monkeypatch.setattr(store, "load", generate)
        response = client.get(path, params)
        assert response.status_code == 200
        assert response.data["metrics"]["revenue"]["value"] == 420000
        assert "no-store" in response["Cache-Control"]
        assert client.get(path, {**params, "branch": str(other.pk)}).status_code == 403
        live = client.get(path, {**params, "mode": "live"})
        assert live.data["metrics"]["revenue"]["value"] is None
        grants = admin.get_effective_permissions() - {"branches.manage"}
        monkeypatch.setattr(admin, "get_effective_permissions", lambda: grants)
        assert client.get(path, {**params, "mode": "live", "branch": str(other.pk)}).status_code == 403
