import logging
from datetime import date as date_type

from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Transaction

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Transaction)
def on_transaction_saved(sender, instance, created, **kwargs):
    """Fire after every Transaction save; dispatches budget recalculation task."""
    try:
        from apps.budgets.tasks import recalculate_budget_spent  # noqa: F401

        txn_date = instance.date
        if isinstance(txn_date, str):
            txn_date = date_type.fromisoformat(txn_date)

        recalculate_budget_spent.delay(
            user_id=str(instance.user_id),
            category_id=str(instance.category_id),
            month=txn_date.replace(day=1).isoformat(),
        )
    except ImportError:
        logger.debug(
            "recalculate_budget_spent not available yet (Budget app not installed). "
            "Transaction id=%s saved without budget recalculation.",
            instance.pk,
        )
