from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Re-run process_recurring_transactions for a specific historical date."

    def add_arguments(self, parser):
        parser.add_argument(
            "--date", required=True, help="Date in YYYY-MM-DD format"
        )

    def handle(self, *args, **options):
        from apps.recurring.tasks import process_recurring_transactions

        run_date = options["date"]
        self.stdout.write(f"Running recurring transactions for {run_date}...")
        process_recurring_transactions(run_date=run_date)
        self.stdout.write(self.style.SUCCESS("Done."))
