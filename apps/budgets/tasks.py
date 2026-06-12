import logging
from decimal import Decimal

from celery import shared_task
from django.db import IntegrityError, transaction
from django.db.models import Sum, Value
from django.db.models.functions import Coalesce

logger = logging.getLogger(__name__)


@shared_task
def recalculate_budget_spent(user_id: str, category_id: str, month: str):
    """
    Called by the Transaction post_save signal.
    Aggregates total spend, checks 80%/100% thresholds, creates Notification records.
    """
    from apps.budgets.models import Budget, Notification
    from apps.transactions.models import Transaction

    try:
        budget = Budget.objects.get(user_id=user_id, category_id=category_id, month=month)
    except Budget.DoesNotExist:
        return

    total_spent = (
        Transaction.objects.filter(
            user_id=user_id,
            category_id=category_id,
            type="expense",
            date__year=budget.month.year,
            date__month=budget.month.month,
        )
        .aggregate(total=Coalesce(Sum("amount"), Value(Decimal("0"))))["total"]
    )

    utilisation = (total_spent / budget.limit_amount * 100) if budget.limit_amount else Decimal("0")

    thresholds = [
        (Decimal("80"), Notification.TYPE_80, "80%"),
        (Decimal("100"), Notification.TYPE_100, "100%"),
    ]
    for threshold_pct, notif_type, label in thresholds:
        if utilisation >= threshold_pct:
            try:
                with transaction.atomic():
                    Notification.objects.create(
                        user_id=user_id,
                        budget=budget,
                        type=notif_type,
                        month=budget.month,
                        message=(
                            f"Your {budget.category.name} budget has reached {label} "
                            f"(₱{total_spent:.2f} of ₱{budget.limit_amount:.2f})."
                        ),
                    )
            except IntegrityError:
                pass

    logger.debug(
        "Budget recalculated: user=%s category=%s month=%s spent=%.2f utilisation=%.1f%%",
        user_id,
        category_id,
        month,
        total_spent,
        utilisation,
    )
