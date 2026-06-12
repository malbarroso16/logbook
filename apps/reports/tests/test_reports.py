import pytest
from unittest.mock import patch, MagicMock
from apps.users.models import User
from apps.reports.models import Report


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username="reporter@example.com",
        email="reporter@example.com",
        password="Pass123!",
    )


@pytest.fixture
def auth_client(user):
    from rest_framework.test import APIClient
    client = APIClient()
    resp = client.post(
        "/api/v1/auth/login",
        {"email": "reporter@example.com", "password": "Pass123!"},
        format="json",
    )
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")
    return client


@pytest.mark.django_db
def test_generate_creates_pending_report(auth_client):
    with patch("apps.reports.views.generate_monthly_report") as mock_task:
        mock_task.delay = MagicMock()
        response = auth_client.post(
            "/api/v1/reports/generate/", {"month": "2026-06-01"}, format="json"
        )
    assert response.status_code == 202
    assert response.data["status"] == "pending"
    assert "report_id" in response.data


@pytest.mark.django_db
def test_generate_requires_month(auth_client):
    response = auth_client.post("/api/v1/reports/generate/", {}, format="json")
    assert response.status_code == 400


@pytest.mark.django_db
def test_list_reports(auth_client, user):
    Report.objects.create(user=user, month="2026-06-01")
    response = auth_client.get("/api/v1/reports/")
    assert response.status_code == 200
    assert len(response.data["results"]) >= 1


@pytest.mark.django_db
def test_report_task_sets_complete_status(user):
    from unittest.mock import patch, MagicMock
    from apps.reports.tasks import generate_monthly_report

    report = Report.objects.create(user=user, month="2026-06-01")

    mock_doc = MagicMock()
    with patch("reportlab.platypus.SimpleDocTemplate", return_value=mock_doc):
        with patch("pathlib.Path.mkdir"):
            generate_monthly_report(str(report.id))

    report.refresh_from_db()
    assert report.status == Report.STATUS_COMPLETE
    assert report.file_path is not None
