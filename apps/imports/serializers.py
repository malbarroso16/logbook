from rest_framework import serializers

from .models import ImportJob


class ImportJobSerializer(serializers.ModelSerializer):
    class Meta:
        model = ImportJob
        fields = (
            "id",
            "status",
            "total_rows",
            "inserted_rows",
            "skipped_rows",
            "failed_rows",
            "result_detail",
            "celery_task_id",
            "error",
            "created_at",
            "completed_at",
        )
        read_only_fields = fields
