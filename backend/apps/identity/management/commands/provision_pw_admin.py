"""One interactive, tenant-bound bootstrap. Never repurpose existing accounts."""

import sys
import uuid
import warnings
from getpass import GetPassWarning, getpass

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django_mongodb_backend.transaction import atomic

from apps.identity.constants import ALL_PERMISSION_CODES
from apps.identity.management.commands.init_foundation import (
    MODELS,
    missing_indexes,
    target_database,
)
from apps.identity.models import Role, User, UserBranchAccess
from apps.organizations.models import Branch, Organization
from common.audit import record_audit_log
from common.models import AuditMetadata
from config.security import add_dev_grant_option, check_roles, check_uri


def private_input(prompt):
    if not sys.stdin.isatty():
        raise CommandError("Use a private interactive terminal.")
    with warnings.catch_warnings():
        # Abort before getpass can fall back to echoing input.
        warnings.simplefilter("error", GetPassWarning)
        return getpass(prompt)


def preflight(allow_dev_atlas_grant):
    cfg = connection.settings_dict
    test = settings.SETTINGS_MODULE == "config.settings.test"
    check_uri(cfg["HOST"], cfg["NAME"], local_test=test)
    db = target_database()
    check_roles(db, allow_dev_atlas_grant=allow_dev_atlas_grant)
    if any(list(missing_indexes(db[m._meta.db_table], m)) for m in MODELS):
        raise CommandError("Required foundation indexes are missing.")
    if not test:
        executor = MigrationExecutor(connection)
        if executor.migration_plan(executor.loader.graph.leaf_nodes()):
            raise CommandError("Review pending migrations before provisioning.")


def target():
    org = Organization.objects.filter(
        code="PW", name="PrintingWorld", is_active=True
    ).first()
    if not org:
        raise CommandError("Initialize the confirmed organization first.")
    hq = Branch.objects.filter(
        organization=org,
        code="PW-HQ",
        name="PrintingWorld HQ",
        is_default=True,
        branch_type="hq",
        status="active",
    ).first()
    if not hq or Branch.objects.filter(organization=org, is_default=True).count() != 1:
        raise CommandError("Expected one active default PrintingWorld HQ.")
    role = Role.objects.filter(code="admin", is_active=True, is_system=True).first()
    if not role or set(role.permission_codes) != set(ALL_PERMISSION_CODES):
        raise CommandError("Review the Admin role before provisioning.")
    if connection.database[User._meta.db_table].find_one(
        {"organization_id": str(org.pk), "role_codes": "admin"},
        {"_id": 1},
        session=connection.session,
    ):
        raise CommandError(
            "An organization administrator already exists. No changes made."
        )
    return org, hq


class Command(BaseCommand):
    help = "Check PW/HQ readiness. Only --apply prompts privately and creates a scoped administrator."

    def add_arguments(self, parser):
        add_dev_grant_option(parser)
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        try:
            preflight(options["allow_dev_atlas_grant"])
            org, hq = target()
            if not options["apply"]:
                self.stdout.write("PW / PW-HQ ready. Preview only. No account written.")
                return
            email = (
                private_input("Preferred administrator email (hidden): ")
                .strip()
                .lower()
            )
            validate_email(email)
            if (
                len(email) > 254
                or email != private_input("Confirm email (hidden): ").strip().lower()
            ):
                raise CommandError("Email confirmation failed.")
            if User.objects.filter(email__iexact=email).exists():
                raise CommandError("Email already in use. No account changed.")
            first = private_input("Preferred given or full name (hidden): ").strip()
            last = private_input("Family name if separate (optional, hidden): ").strip()
            if (
                not first
                or max(len(first), len(last)) > 80
                or not (first + last).isprintable()
            ):
                raise CommandError(
                    "Provide a valid name, up to 80 characters per field."
                )
            password = private_input(
                "New unique password from password manager (hidden): "
            )
            if not password or password != private_input("Confirm password (hidden): "):
                raise CommandError("Password confirmation failed.")
            validate_password(
                password, User(email=email, first_name=first, last_name=last)
            )
            with atomic():
                current, branch = target()
                if (current.pk, branch.pk) != (org.pk, hq.pk) or User.objects.filter(
                    email__iexact=email
                ).exists():
                    raise CommandError(
                        "Target changed or email already in use. Stopping."
                    )
                user = User.objects.create_user(
                    # Unique public_id also serializes concurrent bootstrap attempts with different emails.
                    public_id=uuid.uuid5(
                        uuid.NAMESPACE_URL, f"printingworld:{org.pk}:initial-admin"
                    ),
                    email=email,
                    password=password,
                    first_name=first,
                    last_name=last,
                    organization_id=str(org.pk),
                    default_branch_id=str(hq.pk),
                    user_type="staff",
                    role_codes=["admin"],
                    direct_permissions=[],
                    is_active=True,
                    is_staff=True,
                    is_superuser=False,
                    branch_access=[
                        UserBranchAccess(
                            branch_id=str(hq.pk),
                            branch_code=hq.code,
                            access_level="manager",
                            is_default=True,
                        )
                    ],
                    audit=AuditMetadata(source="provision_pw_admin"),
                )
                if not record_audit_log(
                    action="user.created",
                    resource_type="user",
                    resource_id=str(user.pk),
                    organization_id=str(org.pk),
                    branch_id=str(hq.pk),
                    metadata={"source": "provision_pw_admin", "role_codes": ["admin"]},
                ):
                    raise CommandError("Audit write failed. Provisioning aborted.")
        except CommandError:
            raise
        except ValidationError:
            raise CommandError(
                "Invalid email or password rejected by Django policy."
            ) from None
        except (EOFError, KeyboardInterrupt, GetPassWarning):
            raise CommandError("Secure input unavailable or cancelled.") from None
        except Exception:  # noqa: BLE001 - driver errors can include private document values
            raise CommandError(
                "Provisioning stopped. Verify database scope and account state before retrying."
            ) from None
        self.stdout.write(
            "Created active PW administrator with PW-HQ manager membership. No platform superuser rights."
        )
