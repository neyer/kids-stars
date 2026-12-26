from django.core.management.base import BaseCommand
from django.db import transaction

from stars.management.lookup import add_family_argument, find_kid
from stars.models import StarTransaction


class Command(BaseCommand):
    help = "Delete all transactions for a kid and set their balance to a specific value."

    def add_arguments(self, parser):
        parser.add_argument("kid_name", help="Name of the kid (as stored in Kid.name)")
        parser.add_argument("balance", type=int, help="New balance to set")
        parser.add_argument(
            "--reason",
            default="Balance reset",
            help="Reason recorded on the adjustment transaction",
        )
        add_family_argument(parser)

    def handle(self, *args, **options):
        balance = options["balance"]
        reason = options["reason"]

        kid = find_kid(options["kid_name"], options["family"])

        with transaction.atomic():
            deleted, _ = kid.transactions.all().delete()
            if balance != 0:
                StarTransaction.objects.create(kid=kid, delta=balance, reason=reason)

        self.stdout.write(
            self.style.SUCCESS(
                f"Deleted {deleted} transaction(s) for {kid.name}; balance is now {kid.balance}"
            )
        )
