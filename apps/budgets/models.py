import uuid

from django.conf import settings
from django.db import models


class Budget(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="budgets",
        db_index=True,
    )
    category = models.ForeignKey(
        "transactions.Category",
        on_delete=models.PROTECT,
        related_name="budgets",
    )
    month = models.DateField(help_text="First day of the budget month, e.g. 2026-06-01")
    limit_amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "budgets"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "category", "month"],
                name="unique_budget_per_category_month",
            )
        ]

    def __str__(self) -> str:
        return f"{self.category.name} budget — ₱{self.limit_amount} ({self.month:%B %Y})"


class Notification(models.Model):
    TYPE_80 = "budget_80_pct"
    TYPE_100 = "budget_100_pct"
    TYPE_CHOICES = [
        (TYPE_80, "80% threshold reached"),
        (TYPE_100, "100% threshold reached"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
        db_index=True,
    )
    budget = models.ForeignKey(Budget, on_delete=models.CASCADE, related_name="notifications")
    type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    month = models.DateField(help_text="Copied from budget.month at creation time")
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "budget", "type", "month"],
                name="unique_notification_per_budget_threshold_month",
            )
        ]

    def __str__(self) -> str:
        return f"{self.type} for {self.budget} — read={self.is_read}"
