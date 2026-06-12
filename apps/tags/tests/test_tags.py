import pytest
from django.urls import reverse


@pytest.fixture
def tag(db, user):
    from apps.tags.models import Tag
    return Tag.objects.create(user=user, name="holiday")


@pytest.mark.django_db
def test_create_tag(auth_client):
    url = reverse("tag-list")
    resp = auth_client.post(url, {"name": "food"}, format="json")
    assert resp.status_code == 201
    assert resp.data["name"] == "food"


@pytest.mark.django_db
def test_list_tags(auth_client, tag):
    url = reverse("tag-list")
    resp = auth_client.get(url)
    assert resp.status_code == 200
    assert any(t["name"] == "holiday" for t in resp.data["results"])


@pytest.mark.django_db
def test_delete_tag(auth_client, tag):
    url = reverse("tag-detail", kwargs={"pk": str(tag.id)})
    resp = auth_client.delete(url)
    assert resp.status_code == 204


@pytest.mark.django_db
def test_attach_tag_to_transaction(auth_client, user, tag):
    from datetime import date
    from decimal import Decimal

    from apps.transactions.models import Category, Transaction

    cat = Category.objects.create(name="Food", type="expense")
    txn = Transaction.objects.create(
        user=user,
        category=cat,
        amount=Decimal("100.00"),
        type="expense",
        date=date(2026, 6, 1),
    )
    url = reverse("tag-attach", kwargs={"pk": str(tag.id)})
    resp = auth_client.post(
        url,
        {"content_type": "transaction", "object_id": str(txn.id)},
        format="json",
    )
    assert resp.status_code == 201

    from apps.tags.models import TagAttachment
    assert TagAttachment.objects.filter(tag=tag, object_id=txn.id).exists()


@pytest.mark.django_db
def test_attach_duplicate_returns_409(auth_client, user, tag):
    from datetime import date
    from decimal import Decimal

    from apps.transactions.models import Category, Transaction

    cat = Category.objects.create(name="Food2", type="expense")
    txn = Transaction.objects.create(
        user=user,
        category=cat,
        amount=Decimal("100.00"),
        type="expense",
        date=date(2026, 6, 1),
    )
    url = reverse("tag-attach", kwargs={"pk": str(tag.id)})
    data = {"content_type": "transaction", "object_id": str(txn.id)}
    auth_client.post(url, data, format="json")
    resp = auth_client.post(url, data, format="json")
    assert resp.status_code == 409
