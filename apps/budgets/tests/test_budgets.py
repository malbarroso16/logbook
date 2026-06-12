from decimal import Decimal

import pytest

from apps.budgets.models import Budget, Notification
from apps.budgets.tasks import recalculate_budget_spent
from apps.transactions.models import Category, Transaction
from apps.users.models import User


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username="pedro@example.com",
        email="pedro@example.com",
        password="Peso2024!",
        default_currency="PHP",
    )


@pytest.fixture
def category(db, user):
    return Category.objects.create(user=user, name="Groceries", type="expense")


@pytest.fixture
def budget(db, user, category):
    return Budget.objects.create(
        user=user,
        category=category,
        month="2026-06-01",
        limit_amount=Decimal("5000.00"),
    )


@pytest.mark.django_db
def test_notification_month_is_copied_from_budget(budget):
    notif = Notification.objects.create(
        user=budget.user,
        budget=budget,
        type=Notification.TYPE_80,
        month=budget.month,
        message="Test",
    )
    assert notif.month == budget.month


@pytest.mark.django_db
def test_no_duplicate_notifications_for_same_threshold(budget):
    from django.db import IntegrityError

    Notification.objects.create(
        user=budget.user,
        budget=budget,
        type=Notification.TYPE_80,
        month=budget.month,
        message="First",
    )
    with pytest.raises(IntegrityError):
        Notification.objects.create(
            user=budget.user,
            budget=budget,
            type=Notification.TYPE_80,
            month=budget.month,
            message="Duplicate",
        )


@pytest.mark.django_db
def test_recalculate_creates_80pct_notification(budget, user, category):
    Transaction.objects.create(
        user=user,
        category=category,
        amount=Decimal("4100.00"),
        type="expense",
        date="2026-06-10",
    )
    recalculate_budget_spent(str(user.id), str(category.id), "2026-06-01")
    assert Notification.objects.filter(
        user=user, budget=budget, type=Notification.TYPE_80
    ).exists()
    assert not Notification.objects.filter(
        user=user, budget=budget, type=Notification.TYPE_100
    ).exists()


@pytest.mark.django_db
def test_recalculate_creates_100pct_notification(budget, user, category):
    Transaction.objects.create(
        user=user,
        category=category,
        amount=Decimal("5200.00"),
        type="expense",
        date="2026-06-15",
    )
    recalculate_budget_spent(str(user.id), str(category.id), "2026-06-01")
    assert Notification.objects.filter(type=Notification.TYPE_80).exists()
    assert Notification.objects.filter(type=Notification.TYPE_100).exists()
