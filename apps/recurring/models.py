import uuid

from django.conf import settings
from django.db import models


class RecurringSchedule(models.Model):
    FREQ_DAILY = "daily"
    FREQ_WEEKLY = "weekly"
    FREQ_MONTHLY = "monthly"
    FREQ_YEARLY = "yearly"
    FREQUENCY_CHOICES = [
        (FREQ_DAILY, "Daily"),
        (FREQ_WEEKLY, "Weekly"),
        (FREQ_MONTHLY, "Monthly"),
        (FREQ_YEARLY, "Yearly"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recurring_schedules",
    )
    category = models.ForeignKey("transactions.Category", on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    type = models.CharField(
        max_length=10, choices=[("income", "Income"), ("expense", "Expense")]
    )
    frequency = models.CharField(max_length=10, choices=FREQUENCY_CHOICES)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    next_due_date = models.DateField()
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "recurring_schedules"

    def advance_next_due_date(self):
        """Move next_due_date forward by one frequency period."""
        from dateutil.relativedelta import relativedelta

        d = self.next_due_date
        if self.frequency == self.FREQ_DAILY:
            self.next_due_date = d + relativedelta(days=1)
        elif self.frequency == self.FREQ_WEEKLY:
            self.next_due_date = d + relativedelta(weeks=1)
        elif self.frequency == self.FREQ_MONTHLY:
            self.next_due_date = d + relativedelta(months=1)
        elif self.frequency == self.FREQ_YEARLY:
            self.next_due_date = d + relativedelta(years=1)

    def __str__(self) -> str:
        return f"{self.category.name} {self.frequency} ₱{self.amount}"
