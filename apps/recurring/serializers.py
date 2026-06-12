from rest_framework import serializers

from .models import RecurringSchedule


class RecurringScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecurringSchedule
        fields = (
            "id",
            "category",
            "amount",
            "type",
            "frequency",
            "start_date",
            "end_date",
            "next_due_date",
            "is_active",
            "notes",
            "created_at",
        )
        read_only_fields = ("id", "next_due_date", "created_at")

    def create(self, validated_data):
        validated_data["next_due_date"] = validated_data["start_date"]
        return super().create(validated_data)
