"""Owner-confirmed development business setup. Never provision an account implicitly."""

import os
import re

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection
from django.db.migrations.executor import MigrationExecutor
from django.db.models import Q
from django_mongodb_backend.transaction import atomic
from pymongo.errors import PyMongoError

from apps.identity.management.commands.init_foundation import (
    MODELS,
    missing_indexes,
    target_database,
)
from apps.identity.models import User
from apps.organizations.models import Branch, Organization
from apps.organizations.services import (
    assign_user_to_branch,
    create_branch,
    create_organization,
)
from config.security import add_dev_grant_option, check_roles, check_uri

CONFIRMED = {
    "org_code": "PW",
    "branch_code": "PW-HQ",
    "branch_name": "PrintingWorld HQ",
    "branch_type": "hq",
}
LOCATION = {"city": "Surat", "state": "Gujarat", "country": "India"}


def validate_options(opts):
    if opts["apply"] and opts["dry_run"]:
        raise CommandError("Select either preview or apply.")
    if settings.SETTINGS_MODULE != "config.settings.test" and any(
        opts[k] != value for k, value in CONFIRMED.items()
    ):
        raise CommandError(
            "Only the approved organization and primary branch are supported."
        )
    if any(
        not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}", opts[k])
        for k in ("org_code", "branch_code")
    ):
        raise CommandError("Invalid code.")
    name = opts["branch_name"]
    if (
        not name.strip()
        or name.strip() != name
        or len(name) > 200
        or not name.isprintable()
        or opts["branch_type"] not in dict(Branch.TYPE_CHOICES)
    ):
        raise CommandError("Invalid branch configuration.")


def existing(model, query, expected):
    matches = list(model.objects.filter(query)[:2])
    if not matches:
        return None
    obj = matches[0]
    if (
        len(matches) != 1
        or any(getattr(obj, k) != v for k, v in expected.items())
        or any(getattr(obj.address, k, None) != v for k, v in LOCATION.items())
    ):
        raise CommandError(f"{model.__name__} conflict. No changes authorized.")
    return obj


class Command(BaseCommand):
    help = "Preview PrintingWorld and HQ by default. Use --apply for creation."

    def add_arguments(self, parser):
        add_dev_grant_option(parser)
        for key, value in CONFIRMED.items():
            parser.add_argument("--" + key.replace("_", "-"), default=value)
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument("--dry-run", action="store_true")
        mode.add_argument("--apply", action="store_true")
        parser.add_argument(
            "--link-existing-admin",
            action="store_true",
            help="Requires separate owner approval.",
        )

    def handle(self, *args, **opts):
        validate_options(opts)
        try:
            self.initialize(opts)
        except CommandError:
            raise
        except (DatabaseError, PyMongoError, ImproperlyConfigured, ValueError):
            raise CommandError(
                "Setup stopped. Verify credentials, scope, indexes and record conflicts privately."
            ) from None

    def initialize(self, opts):
        cfg = connection.settings_dict
        check_uri(
            cfg["HOST"],
            cfg["NAME"],
            local_test=settings.SETTINGS_MODULE == "config.settings.test",
        )
        db = target_database()
        dry = not opts["apply"]
        db.command("ping")
        if any(list(missing_indexes(db[m._meta.db_table], m)) for m in MODELS):
            raise CommandError("Initialize required indexes first.")
        blockers = []
        try:
            check_roles(db, allow_dev_atlas_grant=opts["allow_dev_atlas_grant"])
        except ImproperlyConfigured:
            blockers.append("database-scoped readWrite grant required")
        executor = MigrationExecutor(connection)
        pending = executor.migration_plan(executor.loader.graph.leaf_nodes())
        if pending and settings.SETTINGS_MODULE == "config.settings.dev":
            blockers.append(f"{len(pending)} Django migrations pending")
        self.stdout.write(
            f"Target {db.name}. Replica set connected. Foundation indexes verified."
        )
        if blockers:
            self.stdout.write("Apply blocked: " + ", ".join(blockers))
            if not dry:
                raise CommandError("Preflight failed. No writes.")
        with atomic():
            org_data = {
                "code": opts["org_code"],
                "name": "PrintingWorld",
                "base_currency": "INR",
                "timezone": "Asia/Kolkata",
                "is_active": True,
            }
            org = existing(
                Organization,
                Q(code__iexact=opts["org_code"]) | Q(name__iexact="PrintingWorld"),
                org_data,
            )
            if (
                org
                and org.tax_registration
                and any(
                    (
                        org.tax_registration.gstin,
                        org.tax_registration.pan,
                        org.tax_registration.legal_name,
                    )
                )
            ):
                raise CommandError("Review existing registration before proceeding.")
            branch_data = {
                "code": opts["branch_code"],
                "name": opts["branch_name"],
                "branch_type": opts["branch_type"],
                "status": "active",
                "is_default": True,
            }
            query = Q(code__iexact=opts["branch_code"]) | Q(
                name__iexact=opts["branch_name"]
            )
            if org:
                query |= Q(organization_id=org.pk, is_default=True)
            branch = existing(Branch, query, branch_data)
            if branch and (not org or branch.organization_id != org.pk):
                raise CommandError("Branch ownership conflict.")
            self.stdout.write(
                f"Plan: create organizations={int(not org)}, branches={int(not branch)}. Existing business records unchanged."
            )
            if not org:
                org = (
                    Organization(**org_data)
                    if dry
                    else create_organization(
                        validated_data={
                            **org_data,
                            "address": LOCATION,
                            "tax_registration": None,
                        }
                    )
                )
            if not branch:
                branch = (
                    Branch(**branch_data)
                    if dry
                    else create_branch(
                        validated_data={
                            **branch_data,
                            "organization_id": org.pk,
                            "address": LOCATION,
                            "capabilities": None,
                        }
                    )
                )
            if opts["link_existing_admin"]:
                email = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "").strip().lower()
                user = User.objects.filter(
                    email=email,
                    is_active=True,
                    is_staff=True,
                    user_type="staff",
                    is_superuser=False,
                ).first()
                if not email or not user or "admin" not in user.role_codes:
                    raise CommandError("Expected an existing active administrator.")
                if user.organization_id not in (
                    "",
                    str(org.pk) if org.pk else "",
                ) or user.default_branch_id not in ("", str(branch.pk)):
                    raise CommandError("Existing assignment conflicts.")
                if not user.organization_id or not user.default_branch_id:
                    if user.branch_access:
                        raise CommandError("Review existing memberships first.")
                    if dry:
                        self.stdout.write("Would link existing administrator.")
                        return
                    self.stdout.write("Linking existing administrator.")
                    assign_user_to_branch(
                        branch=branch,
                        user=user,
                        access_level="manager",
                        is_default=True,
                    )
        self.stdout.write(
            "Dry run complete. No writes."
            if dry
            else "Development organization and branch verified."
        )
