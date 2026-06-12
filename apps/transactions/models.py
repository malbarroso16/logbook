import uuid

from django.conf import settings
from django.db import models
from django.db.models import Manager
from simple_history.models import HistoricalRecords


class ActiveTransactionQuerySet(models.QuerySet):
    def active(self):
        return self.filter(deleted_at__isnull=True)


class ActiveTransactionManager(Manager):
    def get_queryset(self):
        return ActiveTransactionQuerySet(self.model, using=self._db).active()


class Category(models.Model):
    INCOME = "income"
    EXPENSE = "expense"
    TYPE_CHOICES = [(INCOME, "Income"), (EXPENSE, "Expense")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="categories",
    )
    name = models.CharField(max_length=100)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    color = models.CharField(max_length=7, default="#6B7280")

    class Meta:
        db_table = "categories"
        verbose_name_plural = "categories"
        unique_together = [("user", "name")]

    def __str__(self) -> str:
        return f"{self.name} ({self.type})"


class Transaction(models.Model):
    SOURCE_MANUAL = "manual"
    SOURCE_RECURRING = "recurring"
    SOURCE_IMPORT = "import"
    SOURCE_CHOICES = [
        (SOURCE_MANUAL, "Manual"),
        (SOURCE_RECURRING, "Recurring"),
        (SOURCE_IMPORT, "Import"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="transactions",
        db_index=True,
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="transactions",
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    type = models.CharField(max_length=10, choices=Category.TYPE_CHOICES)
    date = models.DateField(db_index=True)
    notes = models.TextField(blank=True, null=True)
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES, default=SOURCE_MANUAL)
    recurring_schedule = models.ForeignKey(
        "recurring.RecurringSchedule",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )
    import_hash = models.CharField(max_length=64, null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ActiveTransactionManager()
    all_objects = Manager()

    history = HistoricalRecords()

    class Meta:
        db_table = "transactions"
        indexes = [
            models.Index(fields=["user", "date"]),
            models.Index(fields=["user", "category"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "import_hash"],
                condition=models.Q(import_hash__isnull=False),
                name="unique_user_import_hash",
            )
        ]

    def __str__(self) -> str:
        return f"₱{self.amount} {self.type} on {self.date}"
