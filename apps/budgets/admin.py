from django.contrib import admin

from .models import Budget, Notification


def mark_notifications_read(modeladmin, request, queryset):
    queryset.update(is_read=True)


mark_notifications_read.short_description = "Mark selected notifications as read"


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ("user", "category", "month", "limit_amount")
    list_filter = ("month",)
    search_fields = ("user__email", "category__name")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "budget", "type", "is_read", "created_at")
    list_filter = ("type", "is_read")
    search_fields = ("user__email",)
    actions = [mark_notifications_read]
