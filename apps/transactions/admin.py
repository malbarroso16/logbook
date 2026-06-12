from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import Category, Transaction


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "type", "user", "color")
    list_filter = ("type",)
    search_fields = ("name",)


@admin.register(Transaction)
class TransactionAdmin(SimpleHistoryAdmin):
    list_display = ("user", "amount", "type", "category", "date", "source", "deleted_at")
    list_filter = ("type", "source", "category")
    search_fields = ("notes", "user__email")
    readonly_fields = ("import_hash", "created_at", "updated_at")
