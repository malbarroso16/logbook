from django.contrib.contenttypes.models import ContentType
from rest_framework import serializers

from apps.budgets.models import Budget
from apps.transactions.models import Transaction

from .models import Tag

CONTENT_TYPE_MAP = {"transaction": Transaction, "budget": Budget}


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ("id", "name", "created_at")
        read_only_fields = ("id", "created_at")


class TagAttachmentSerializer(serializers.Serializer):
    content_type = serializers.ChoiceField(choices=list(CONTENT_TYPE_MAP.keys()))
    object_id = serializers.UUIDField()

    def validate(self, data):
        data["content_type_obj"] = ContentType.objects.get_for_model(
            CONTENT_TYPE_MAP[data["content_type"]]
        )
        return data
