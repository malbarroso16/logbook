from datetime import date
from decimal import Decimal

import pytest


@pytest.fixture
def transactions(db, user):
    from apps.transactions.models import Category, Transaction

    cat_food = Category.objects.create(name="Food", type="expense")
    cat_transport = Category.objects.create(name="Transport", type="expense")

    Transaction.objects.bulk_create([
        Transaction(
            user=user, category=cat_food, amount=Decimal("300.00"),
            type="expense", date=date(2026, 6, 5),
        ),
        Transaction(
            user=user, category=cat_food, amount=Decimal("200.00"),
            type="expense", date=date(2026, 6, 10),
        ),
        Transaction(
            user=user, category=cat_transport, amount=Decimal("100.00"),
            type="expense", date=date(2026, 6, 12),
        ),
        Transaction(
            user=user, category=cat_food, amount=Decimal("50000.00"),
            type="income", date=date(2026, 6, 1),
        ),
    ])


@pytest.mark.django_db
def test_analytics_summary(auth_client, transactions):
    resp = auth_client.get("/api/v1/analytics/summary?from=2026-06-01&to=2026-06-30")
    assert resp.status_code == 200
    assert float(resp.data["total_income"]) == 50000.0
    assert float(resp.data["total_expenses"]) == 600.0
    assert float(resp.data["net"]) == 49400.0


@pytest.mark.django_db
def test_analytics_by_category(auth_client, transactions):
    resp = auth_client.get("/api/v1/analytics/by-category?from=2026-06-01&to=2026-06-30")
    assert resp.status_code == 200
    results = resp.data["results"]
    assert results[0]["category_name"] == "Food"
    assert float(results[0]["total"]) == 500.0


@pytest.mark.django_db
def test_analytics_by_month(auth_client, transactions):
    resp = auth_client.get("/api/v1/analytics/by-month")
    assert resp.status_code == 200
    months = [r["month"] for r in resp.data["results"]]
    assert "2026-06" in months


@pytest.mark.django_db
def test_analytics_by_tag(auth_client, user, transactions):
    from django.contrib.contenttypes.models import ContentType

    from apps.tags.models import Tag, TagAttachment
    from apps.transactions.models import Transaction

    tag = Tag.objects.create(user=user, name="holiday")
    txn = Transaction.objects.filter(user=user, type="expense").first()
    ct = ContentType.objects.get_for_model(Transaction)
    TagAttachment.objects.create(tag=tag, content_type=ct, object_id=txn.id)

    resp = auth_client.get("/api/v1/analytics/by-tag")
    assert resp.status_code == 200
    assert len(resp.data["results"]) >= 1
    assert resp.data["results"][0]["tag"] == "holiday"
