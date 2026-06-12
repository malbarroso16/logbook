from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Register the nightly process_recurring_transactions Celery Beat task."

    def handle(self, *args, **options):
        from django_celery_beat.models import CrontabSchedule, PeriodicTask

        schedule, _ = CrontabSchedule.objects.get_or_create(
            minute="0",
            hour="0",
            day_of_week="*",
            day_of_month="*",
            month_of_year="*",
        )
        task, created = PeriodicTask.objects.get_or_create(
            name="Process Recurring Transactions",
            defaults={
                "task": "apps.recurring.tasks.process_recurring_transactions",
                "crontab": schedule,
                "enabled": True,
            },
        )
        if not created:
            task.crontab = schedule
            task.enabled = True
            task.save()
        verb = "Created" if created else "Updated"
        self.stdout.write(self.style.SUCCESS(f"{verb} periodic task."))
