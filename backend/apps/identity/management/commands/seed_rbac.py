"""Management command to seed default RBAC permissions and roles."""

import os

from django.core.management.base import BaseCommand

from apps.identity.models import User
from apps.identity.services import create_user_account, seed_default_rbac


class Command(BaseCommand):
    help = "Idempotently seed canonical granular permissions and the 6 initial RBAC roles."

    def add_arguments(self, parser):
        parser.add_argument(
            "--bootstrap-admin",
            action="store_true",
            help="Create an initial admin user from BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD env vars.",
        )

    def handle(self, *args, **options):
        summary = seed_default_rbac()
        self.stdout.write(
            self.style.SUCCESS(
                f"RBAC seeded: {summary['permissions_total']} permissions "
                f"({summary['permissions_created']} created), "
                f"{summary['roles_total']} roles ({summary['roles_created']} created)."
            )
        )

        if options["bootstrap_admin"]:
            email = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "").strip().lower()
            password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")
            if not email or not password:
                self.stderr.write(
                    self.style.WARNING(
                        "Skipping bootstrap admin: set BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD."
                    )
                )
                return

            if User.objects.filter(email=email).exists():
                self.stdout.write(self.style.NOTICE("Account already exists. No account changes made."))
                return

            from django.contrib.auth.password_validation import validate_password
            from django.core.exceptions import ValidationError
            from django.core.management.base import CommandError
            from django.core.validators import validate_email

            try:
                validate_email(email)
                validate_password(password)
            except ValidationError:
                raise CommandError("Invalid bootstrap email or weak password.") from None

            user = create_user_account(
                email=email,
                password=password,
                first_name="System",
                last_name="Admin",
                user_type=User.USER_TYPE_STAFF,
                role_codes=["admin"],
            )
            user.is_superuser = True
            user.save(update_fields=["is_superuser", "updated_at"])
            self.stdout.write(self.style.SUCCESS("Created bootstrap administrator."))
