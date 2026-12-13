"""Read-only deployment preflight for database-scoped runtime accounts."""

from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from config.security import add_dev_grant_option, check_roles, check_uri


class Command(BaseCommand):
    help = "Verify a single database-scoped readWrite identity without printing credentials."

    def add_arguments(self, parser):
        add_dev_grant_option(parser)

    def handle(self, *args, **options):
        try:
            cfg = connection.settings_dict
            check_uri(
                cfg["HOST"], cfg["NAME"], local_test=cfg["NAME"] == "printingworld_test"
            )
            db = connection.database
            if db.name != cfg["NAME"] or not db.client.admin.command("hello").get(
                "setName"
            ):
                raise CommandError("Replica set or target mismatch.")
            exception_used = check_roles(
                db, allow_dev_atlas_grant=options["allow_dev_atlas_grant"]
            )
            db.roles.find_one({}, {"_id": 1})
        except Exception:  # noqa: BLE001 - driver diagnostics may include private configuration
            raise CommandError(
                "Database preflight failed. Check TLS, replica set, database and scoped readWrite grant."
            ) from None
        if exception_used:
            self.stdout.write("Development exception verified. Grant remains broad.")
        else:
            self.stdout.write(
                "Scoped readWrite role, replica set and role read verified."
            )
