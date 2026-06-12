import pytest
from rest_framework.test import APIClient


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def register_payload():
    return {
        "email": "juan@example.com",
        "password": "Mahal2024!",
        "default_currency": "PHP",
    }


@pytest.mark.django_db
def test_register_creates_user_and_returns_jwt(client, register_payload):
    response = client.post("/api/v1/auth/register", register_payload, format="json")
    assert response.status_code == 201
    assert "access" in response.data
    assert "refresh" in response.data
    assert response.data["user"]["email"] == "juan@example.com"
    assert response.data["user"]["default_currency"] == "PHP"


@pytest.mark.django_db
def test_register_rejects_duplicate_email(client, register_payload):
    client.post("/api/v1/auth/register", register_payload, format="json")
    response = client.post("/api/v1/auth/register", register_payload, format="json")
    assert response.status_code == 400


@pytest.mark.django_db
def test_login_returns_jwt(client, register_payload):
    client.post("/api/v1/auth/register", register_payload, format="json")
    response = client.post(
        "/api/v1/auth/login",
        {"email": "juan@example.com", "password": "Mahal2024!"},
        format="json",
    )
    assert response.status_code == 200
    assert "access" in response.data


@pytest.mark.django_db
def test_login_rejects_wrong_password(client, register_payload):
    client.post("/api/v1/auth/register", register_payload, format="json")
    response = client.post(
        "/api/v1/auth/login",
        {"email": "juan@example.com", "password": "WrongPassword!"},
        format="json",
    )
    assert response.status_code == 401


@pytest.mark.django_db
def test_me_returns_profile_when_authenticated(client, register_payload):
    reg = client.post("/api/v1/auth/register", register_payload, format="json")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {reg.data['access']}")
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 200
    assert response.data["email"] == "juan@example.com"


@pytest.mark.django_db
def test_me_returns_401_without_token(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
