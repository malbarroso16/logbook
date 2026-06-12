from rest_framework import serializers

from apps.transactions.models import Category

from .models import Budget, Notification


class _CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "type")


class BudgetSerializer(serializers.ModelSerializer):
    category = _CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        source="category",
        write_only=True,
    )
    spent = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True, default=0)
    remaining = serializers.SerializerMethodField()
    utilisation_pct = serializers.SerializerMethodField()

    class Meta:
        model = Budget
        fields = (
            "id",
            "category",
            "category_id",
            "month",
            "limit_amount",
            "spent",
            "remaining",
            "utilisation_pct",
        )
        read_only_fields = ("id",)

    def get_remaining(self, obj):
        spent = float(getattr(obj, "spent", 0) or 0)
        limit = float(obj.limit_amount or 0)
        return round(limit - spent, 2)

    def get_utilisation_pct(self, obj):
        spent = float(getattr(obj, "spent", 0) or 0)
        limit = float(obj.limit_amount or 0)
        return round((spent / limit * 100) if limit else 0, 1)


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ("id", "budget", "type", "month", "message", "is_read", "created_at")
        read_only_fields = ("id", "budget", "type", "month", "message", "created_at")
