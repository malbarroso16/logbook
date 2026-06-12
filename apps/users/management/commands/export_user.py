import csv
import sys

from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Export all transactions for a user to CSV."

    def add_arguments(self, parser):
        parser.add_argument("email", help="User email address")
        parser.add_argument(
            "--output",
            default="-",
            help="Output file path (default: stdout)",
        )

    def handle(self, *args, **options):
        from apps.transactions.models import Transaction
        from apps.users.models import User

        email = options["email"]
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise CommandError(f"No user found with email: {email}")

        transactions = (
            Transaction.all_objects.filter(user=user)
            .select_related("category")
            .order_by("date")
        )

        output = options["output"]
        if output == "-":
            writer = csv.writer(sys.stdout)
        else:
            f = open(output, "w", newline="")
            writer = csv.writer(f)

        columns = ["id", "date", "type", "amount", "category", "notes", "source", "deleted_at"]
        writer.writerow(columns)
        for txn in transactions:
            writer.writerow([
                str(txn.id),
                txn.date.isoformat(),
                txn.type,
                str(txn.amount),
                txn.category.name,
                txn.notes or "",
                txn.source,
                txn.deleted_at.isoformat() if txn.deleted_at else "",
            ])

        if output != "-":
            f.close()
            self.stdout.write(self.style.SUCCESS(f"Exported to {output}"))
        else:
            self.stderr.write(self.style.SUCCESS(f"Exported {transactions.count()} transactions."))
