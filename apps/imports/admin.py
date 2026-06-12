from django.contrib import admin

from .models import ImportJob


@admin.register(ImportJob)
class ImportJobAdmin(admin.ModelAdmin):
    list_display = (
        "user", "status", "total_rows", "inserted_rows",
        "skipped_rows", "failed_rows", "created_at",
    )
    list_filter = ("status",)
    search_fields = ("user__email",)
    readonly_fields = ("celery_task_id", "result_detail", "created_at", "completed_at")
