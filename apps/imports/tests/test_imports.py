import io

import pytest

from apps.imports.models import ImportJob
from apps.imports.tasks import process_csv_import
from apps.users.models import User


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username="importer@example.com",
        email="importer@example.com",
        password="Pass123!",
    )


VALID_CSV = """date,amount,type,category,description
2026-06-10,500.00,expense,Dining,Restaurant dinner
2026-06-11,200.00,expense,Transport,Grab fare
2026-06-12,300.00,expense,Dining,Lunch with team
2026-06-10,500.00,expense,Dining,Restaurant dinner
INVALID_DATE,abc,expense,Dining,Bad row
"""


@pytest.mark.django_db
def test_csv_import_counts(user, tmp_path, settings):
    settings.MEDIA_ROOT = str(tmp_path)
    csv_file = tmp_path / "test.csv"
    csv_file.write_text(VALID_CSV)

    job = ImportJob.objects.create(
        user=user,
        csv_file="imports/test.csv",
        status=ImportJob.STATUS_PENDING,
    )
    # Write the file to the expected media path
    media_imports = tmp_path / "imports"
    media_imports.mkdir(exist_ok=True)
    (media_imports / "test.csv").write_text(VALID_CSV)

    process_csv_import(str(job.id))

    job.refresh_from_db()
    assert job.status == ImportJob.STATUS_COMPLETE
    assert job.inserted_rows == 3
    assert job.skipped_rows == 1
    assert job.failed_rows == 1


@pytest.mark.django_db
def test_csv_upload_size_limit(user):
    from rest_framework.test import APIClient
    client = APIClient()
    resp = client.post(
        "/api/v1/auth/login",
        {"email": "importer@example.com", "password": "Pass123!"},
        format="json",
    )
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")

    # Create a file bigger than 10MB
    large_content = b"x" * (11 * 1024 * 1024)
    large_file = io.BytesIO(large_content)
    large_file.name = "big.csv"
    response = client.post("/api/v1/import/csv/", {"file": large_file}, format="multipart")
    assert response.status_code == 400
