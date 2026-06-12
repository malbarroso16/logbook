from django.contrib import admin

from .models import RecurringSchedule


@admin.register(RecurringSchedule)
class RecurringScheduleAdmin(admin.ModelAdmin):
    list_display = ("user", "category", "amount", "type", "frequency", "next_due_date", "is_active")
    list_filter = ("frequency", "is_active", "type")
    search_fields = ("user__email", "category__name")
