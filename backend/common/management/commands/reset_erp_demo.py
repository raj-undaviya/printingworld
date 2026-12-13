from .seed_erp_demo import Command as SeedCommand


class Command(SeedCommand):
    help = "Reset only an exact approved ERP demo generation. Never drops collections."
    reset = True
