# conftest.py — root conftest; DJANGO_SETTINGS_MODULE is set in pyproject.toml pytest.ini_options.
from pathlib import Path

import pytest
from rest_framework.test import APIClient

_FAILURE_LOG = Path("test-failures.log")


def pytest_sessionstart(session):
    _FAILURE_LOG.write_text("", encoding="utf-8")


def pytest_runtest_logreport(report):
    if report.failed:
        with _FAILURE_LOG.open("a", encoding="utf-8") as f:
            f.write(f"\n{'=' * 72}\n")
            f.write(f"FAILED [{report.when}]: {report.nodeid}\n")
            f.write(f"{'=' * 72}\n")
            f.write(str(report.longrepr))
            f.write("\n")


@pytest.fixture
def user(db):
    from apps.users.models import User
    return User.objects.create_user(
        username="testuser",
        email="test@example.com",
        password="TestPass123!",
    )


@pytest.fixture
def auth_client(user):
    client = APIClient()
    resp = client.post(
        "/api/v1/auth/login",
        {"email": "test@example.com", "password": "TestPass123!"},
        format="json",
    )
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")
    return client
