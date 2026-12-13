"""Add missing development indexes without dropping or rewriting collections."""

import os

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from pymongo import IndexModel
from pymongo.errors import PyMongoError

from apps.identity.models import (
    PasswordResetToken,
    Permission,
    RevokedToken,
    Role,
    User,
)
from apps.organizations.models import Branch, Organization
from common.models import AuditLog
from config.security import check_roles

MODELS = (
    Permission,
    Role,
    User,
    Organization,
    Branch,
    AuditLog,
    RevokedToken,
    PasswordResetToken,
)


def target_database():
    cfg = connection.settings_dict
    allowed = (
        settings.SETTINGS_MODULE == "config.settings.dev"
        and cfg["NAME"] == "printingworld_dev"
    ) or (
        settings.SETTINGS_MODULE == "config.settings.test"
        and os.getenv("PW_LIVE_TESTS") == "1"
        and os.getenv("MONGODB_TEST_DATABASE") == cfg["NAME"] == "printingworld_test"
    )
    if not allowed or not cfg.get("HOST") or cfg["ENGINE"] != "django_mongodb_backend":
        raise CommandError(
            "Expected a configured development or isolated test database."
        )
    connection.ensure_connection()
    db = connection.database
    if db.name != cfg["NAME"] or not db.client.admin.command("hello").get("setName"):
        raise CommandError("Expected the selected replica-set database.")
    if settings.SETTINGS_MODULE == "config.settings.test":
        check_roles(db)
    return db


def definitions(model):
    meta = model._meta
    result = {}
    for field in meta.local_fields:
        if not field.primary_key and (field.unique or field.db_index):
            result[((field.column, 1),)] = (
                field.column + ("_uniq" if field.unique else "_idx"),
                field.unique,
            )
    for index in meta.indexes:
        keys = tuple(
            (meta.get_field(f.lstrip("-")).column, -1 if f.startswith("-") else 1)
            for f in index.fields
        )
        result.setdefault(keys, (index.name, False))
    return result


def missing_indexes(collection, model):
    existing = collection.index_information()
    for keys, (name, unique) in definitions(model).items():
        matches = [index for index in existing.values() if tuple(index["key"]) == keys]
        if any(
            not i.get("sparse")
            and "partialFilterExpression" not in i
            and bool(i.get("unique")) == unique
            for i in matches
        ):
            continue
        if matches or name in existing:
            raise CommandError(
                f"Review conflicting index on {model._meta.db_table} before proceeding."
            )
        yield IndexModel(list(keys), name=name, unique=unique)


class Command(BaseCommand):
    help = "Inspect foundation indexes. Use --apply to add missing indexes only."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        try:
            db = target_database()
            plan = [(m, list(missing_indexes(db[m._meta.db_table], m))) for m in MODELS]
            for model, missing in plan:
                collection = db[model._meta.db_table]
                if missing and options["apply"]:
                    collection.create_indexes(missing)
                    if list(missing_indexes(collection, model)):
                        raise CommandError("Index verification failed.")
                self.stdout.write(
                    f"{collection.name}: {len(missing)} {'added' if options['apply'] else 'missing'}"
                )
        except PyMongoError as exc:
            raise CommandError(
                f"Index setup stopped ({type(exc).__name__}). Check access and duplicate keys."
            ) from None
