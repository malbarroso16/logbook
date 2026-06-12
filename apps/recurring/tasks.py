import logging
from datetime import date

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task
def process_recurring_transactions(run_date: str | None = None):
    """
    Nightly task registered via django-celery-beat at midnight.
    Finds all active schedules due on or before today, creates Transaction records,
    advances next_due_date.
    """
    from apps.recurring.models import RecurringSchedule
    from apps.transactions.models import Transaction

    today = date.fromisoformat(run_date) if run_date else date.today()

    due_schedules = RecurringSchedule.objects.filter(
        is_active=True,
        next_due_date__lte=today,
    ).select_related("user", "category")

    created_count = 0
    for schedule in due_schedules:
        if schedule.end_date and today > schedule.end_date:
            schedule.is_active = False
            schedule.save()
            continue

        Transaction.all_objects.create(
            user=schedule.user,
            category=schedule.category,
            amount=schedule.amount,
            type=schedule.type,
            date=today,
            notes=schedule.notes,
            source=Transaction.SOURCE_RECURRING,
            recurring_schedule=schedule,
        )
        schedule.advance_next_due_date()
        schedule.save()
        created_count += 1

    logger.info(
        "process_recurring_transactions: created %d transactions for %s",
        created_count,
        today,
    )
