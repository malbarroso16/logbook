from django.contrib import admin

from .models import Report


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("user", "month", "status", "created_at", "completed_at")
    list_filter = ("status",)
    search_fields = ("user__email",)
    readonly_fields = ("celery_task_id", "file_path", "created_at", "completed_at")
