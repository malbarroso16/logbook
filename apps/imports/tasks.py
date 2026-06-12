import csv
import hashlib
import logging
import os

from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def process_csv_import(self, job_id: str):
    """
    Process a CSV import job.
    - Validates each row with TransactionImportForm.
    - Deduplicates by SHA-256 hash of (user_id, date, amount, description).
    - Bulk inserts valid, non-duplicate rows.
    - Deletes the uploaded file in a finally block.
    """
    from apps.imports.forms import TransactionImportForm
    from apps.imports.models import ImportJob
    from apps.transactions.models import Category, Transaction

    job = ImportJob.objects.get(pk=job_id)
    job.status = ImportJob.STATUS_PROCESSING
    job.celery_task_id = self.request.id
    job.save()

    csv_path = job.csv_file.path
    result_detail = []

    try:
        with open(csv_path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        job.total_rows = len(rows)
        job.save()

        to_insert = []
        seen_hashes: set[str] = set()
        for i, row in enumerate(rows, start=1):
            form = TransactionImportForm(data=row)
            if not form.is_valid():
                result_detail.append({"row": i, "status": "failed", "errors": form.errors})
                job.failed_rows += 1
                continue

            data = form.cleaned_data
            raw = f"{job.user_id}|{data['date']}|{data['amount']}|{data.get('description', '')}"
            import_hash = hashlib.sha256(raw.encode()).hexdigest()

            already_in_db = Transaction.all_objects.filter(
                user=job.user, import_hash=import_hash
            ).exists()
            if import_hash in seen_hashes or already_in_db:
                result_detail.append({"row": i, "status": "duplicate"})
                job.skipped_rows += 1
                continue

            seen_hashes.add(import_hash)
            category, _ = Category.objects.get_or_create(
                user=job.user,
                name=data["category"],
                defaults={"type": data["type"]},
            )
            to_insert.append(
                Transaction(
                    user=job.user,
                    category=category,
                    amount=data["amount"],
                    type=data["type"],
                    date=data["date"],
                    notes=data.get("description", ""),
                    source=Transaction.SOURCE_IMPORT,
                    import_hash=import_hash,
                )
            )
            result_detail.append({"row": i, "status": "inserted"})

        Transaction.all_objects.bulk_create(to_insert, ignore_conflicts=True)
        job.inserted_rows = len(to_insert)
        job.status = ImportJob.STATUS_COMPLETE
        job.completed_at = timezone.now()
        job.result_detail = result_detail
        job.save()

    except Exception as exc:
        logger.exception("CSV import failed for job_id=%s", job_id)
        job.status = ImportJob.STATUS_FAILED
        job.error = str(exc)
        job.result_detail = result_detail
        job.save()
        raise

    finally:
        if os.path.exists(csv_path):
            os.remove(csv_path)
            logger.debug("Deleted uploaded CSV file: %s", csv_path)
