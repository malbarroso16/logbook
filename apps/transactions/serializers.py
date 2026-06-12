from rest_framework import serializers

from .models import Category, Transaction


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "type", "color")
        read_only_fields = ("id",)


class TransactionSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        source="category",
        write_only=True,
    )

    class Meta:
        model = Transaction
        fields = (
            "id",
            "amount",
            "type",
            "category",
            "category_id",
            "date",
            "notes",
            "source",
            "recurring_schedule",
            "import_hash",
            "created_at",
        )
        read_only_fields = ("id", "source", "import_hash", "created_at")


class HistoricalTransactionSerializer(serializers.Serializer):
    history_id = serializers.IntegerField()
    history_date = serializers.DateTimeField()
    history_type = serializers.CharField()
    history_user = serializers.UUIDField(allow_null=True)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    type = serializers.CharField()
    date = serializers.DateField()
    notes = serializers.CharField(allow_null=True)
