from django.core.management.base import BaseCommand, CommandError

from common.demo.store import VERSION, manage


class Command(BaseCommand):
    help = "Verify or publish a coherent ERP demo exclusively in printingworld_demo."
    reset = False
    requires_system_checks = ()

    def add_arguments(self, p):
        group = p.add_mutually_exclusive_group(required=True)
        group.add_argument("--dry-run", action="store_true")
        group.add_argument("--apply", action="store_true")
        p.add_argument("--seed", type=int, default=252)
        p.add_argument("--customers", type=int, default=250)
        if self.reset:
            p.add_argument("--confirm-approved-version")

    def handle(self, *args, **opts):
        if (
            self.reset
            and opts["apply"]
            and opts.get("confirm_approved_version") != VERSION
        ):
            raise CommandError("Explicit owner approval and matching version required.")
        try:
            changed, counts = manage(
                apply=opts["apply"],
                reset=self.reset,
                seed=opts["seed"],
                customers=opts["customers"],
            )
        except Exception as err:  # noqa: BLE001 - redact driver details
            raise CommandError(
                f"Demo operation stopped ({type(err).__name__}). Check development scope, connectivity and dataset identity."
            ) from None
        action = "reset" if self.reset else "seed"
        mode = "verified" if opts["apply"] else "dry-run"
        self.stdout.write(
            f"printingworld_demo.erp_demo {VERSION} {mode} {action} change={changed} scenario={counts}"
        )
