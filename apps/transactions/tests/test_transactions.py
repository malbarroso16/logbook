import pytest
from rest_framework.test import APIClient

from apps.transactions.models import Category, Transaction
from apps.users.models import User


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username="maria@example.com",
        email="maria@example.com",
        password="Secure123!",
        default_currency="PHP",
    )


@pytest.fixture
def category(db, user):
    return Category.objects.create(user=user, name="Groceries", type="expense")


@pytest.fixture
def auth_client(user):
    client = APIClient()
    response = client.post(
        "/api/v1/auth/login",
        {"email": "maria@example.com", "password": "Secure123!"},
        format="json",
    )
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
    return client


@pytest.fixture
def txn_payload(category):
    return {
        "amount": "1850.00",
        "type": "expense",
        "category_id": str(category.id),
        "date": "2026-06-07",
        "notes": "Monthly rent",
    }


@pytest.mark.django_db
def test_create_transaction(auth_client, txn_payload):
    response = auth_client.post("/api/v1/transactions/", txn_payload, format="json")
    assert response.status_code == 201
    assert response.data["amount"] == "1850.00"
    assert response.data["notes"] == "Monthly rent"


@pytest.mark.django_db
def test_list_transactions_excludes_soft_deleted(auth_client, txn_payload):
    created = auth_client.post("/api/v1/transactions/", txn_payload, format="json")
    txn_id = created.data["id"]
    auth_client.delete(f"/api/v1/transactions/{txn_id}/")
    response = auth_client.get("/api/v1/transactions/")
    assert response.status_code == 200
    # CursorPagination returns results list (no count field)
    assert response.data["results"] == []


@pytest.mark.django_db
def test_soft_delete_sets_deleted_at(auth_client, txn_payload, user):
    created = auth_client.post("/api/v1/transactions/", txn_payload, format="json")
    txn_id = created.data["id"]
    auth_client.delete(f"/api/v1/transactions/{txn_id}/")
    txn = Transaction.all_objects.get(pk=txn_id)
    assert txn.deleted_at is not None


@pytest.mark.django_db
def test_another_user_cannot_access_transaction(auth_client, txn_payload):
    created = auth_client.post("/api/v1/transactions/", txn_payload, format="json")
    txn_id = created.data["id"]
    User.objects.create_user(
        username="other@example.com", email="other@example.com", password="Other123!"
    )
    other_client = APIClient()
    resp = other_client.post(
        "/api/v1/auth/login",
        {"email": "other@example.com", "password": "Other123!"},
        format="json",
    )
    other_client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")
    response = other_client.get(f"/api/v1/transactions/{txn_id}/")
    assert response.status_code in (403, 404)


@pytest.mark.django_db
def test_history_endpoint_returns_snapshots(auth_client, txn_payload):
    created = auth_client.post("/api/v1/transactions/", txn_payload, format="json")
    txn_id = created.data["id"]
    auth_client.patch(
        f"/api/v1/transactions/{txn_id}/",
        {"notes": "Updated rent note"},
        format="json",
    )
    response = auth_client.get(f"/api/v1/transactions/{txn_id}/history/")
    assert response.status_code == 200
    assert len(response.data) >= 2


@pytest.mark.django_db
def test_signal_fires_on_save_without_exception(user, category):
    txn = Transaction.objects.create(
        user=user,
        category=category,
        amount="500.00",
        type="expense",
        date="2026-06-01",
    )
    assert txn.pk is not None
