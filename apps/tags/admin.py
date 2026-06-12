from django.contrib import admin

from .models import Tag, TagAttachment


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "created_at")
    search_fields = ("name", "user__email")


@admin.register(TagAttachment)
class TagAttachmentAdmin(admin.ModelAdmin):
    list_display = ("tag", "content_type", "object_id")
