from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse

from apps.recurring.models import RecurringSchedule


@pytest.fixture
def category(db):
    from apps.transactions.models import Category
    return Category.objects.create(name="Utilities", type="expense")


@pytest.fixture
def schedule(db, user, category):
    return RecurringSchedule.objects.create(
        user=user,
        category=category,
        amount=Decimal("1200.00"),
        type="expense",
        frequency=RecurringSchedule.FREQ_MONTHLY,
        start_date=date(2026, 1, 31),
        next_due_date=date(2026, 1, 31),
    )


@pytest.mark.django_db
def test_advance_next_due_date_monthly_end_of_jan(schedule):
    """Jan 31 monthly → Feb 28 (not Feb 31 which doesn't exist)."""
    schedule.advance_next_due_date()
    assert schedule.next_due_date == date(2026, 2, 28)


@pytest.mark.django_db
def test_advance_next_due_date_weekly(user, category):
    s = RecurringSchedule.objects.create(
        user=user,
        category=category,
        amount=Decimal("100.00"),
        type="expense",
        frequency=RecurringSchedule.FREQ_WEEKLY,
        start_date=date(2026, 6, 1),
        next_due_date=date(2026, 6, 1),
    )
    s.advance_next_due_date()
    assert s.next_due_date == date(2026, 6, 8)


@pytest.mark.django_db
def test_process_recurring_creates_transaction(user, category):
    from apps.recurring.tasks import process_recurring_transactions
    from apps.transactions.models import Transaction

    RecurringSchedule.objects.create(
        user=user,
        category=category,
        amount=Decimal("500.00"),
        type="expense",
        frequency=RecurringSchedule.FREQ_MONTHLY,
        start_date=date(2026, 6, 1),
        next_due_date=date(2026, 6, 1),
    )
    process_recurring_transactions(run_date="2026-06-01")
    assert Transaction.all_objects.filter(user=user, source="recurring").count() == 1


@pytest.mark.django_db
def test_process_recurring_advances_next_due(user, category):
    from apps.recurring.tasks import process_recurring_transactions

    s = RecurringSchedule.objects.create(
        user=user,
        category=category,
        amount=Decimal("500.00"),
        type="expense",
        frequency=RecurringSchedule.FREQ_MONTHLY,
        start_date=date(2026, 6, 1),
        next_due_date=date(2026, 6, 1),
    )
    process_recurring_transactions(run_date="2026-06-01")
    s.refresh_from_db()
    assert s.next_due_date == date(2026, 7, 1)


@pytest.mark.django_db
def test_recurring_list_endpoint(auth_client, schedule):
    url = reverse("recurring-list")
    resp = auth_client.get(url)
    assert resp.status_code == 200
    assert len(resp.data["results"]) == 1


@pytest.mark.django_db
def test_recurring_delete_sets_inactive(auth_client, schedule):
    url = reverse("recurring-detail", kwargs={"pk": str(schedule.id)})
    resp = auth_client.delete(url)
    assert resp.status_code == 204
    schedule.refresh_from_db()
    assert schedule.is_active is False


@pytest.mark.django_db
def test_expired_schedule_deactivated(user, category):
    from apps.recurring.tasks import process_recurring_transactions

    s = RecurringSchedule.objects.create(
        user=user,
        category=category,
        amount=Decimal("500.00"),
        type="expense",
        frequency=RecurringSchedule.FREQ_MONTHLY,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 5, 31),
        next_due_date=date(2026, 6, 1),
    )
    process_recurring_transactions(run_date="2026-06-01")
    s.refresh_from_db()
    assert s.is_active is False
