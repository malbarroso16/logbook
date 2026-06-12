from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.pagination import CursorPagination
from rest_framework.response import Response

from apps.users.permissions import IsOwner

from .models import Category, Transaction
from .serializers import CategorySerializer, HistoricalTransactionSerializer, TransactionSerializer


class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        return Category.objects.filter(user=self.request.user).order_by("name")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class TransactionCursorPagination(CursorPagination):
    ordering = "-created_at"
    page_size = 20


class TransactionViewSet(viewsets.ModelViewSet):
    serializer_class = TransactionSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwner]
    pagination_class = TransactionCursorPagination

    def get_queryset(self):
        qs = Transaction.objects.filter(user=self.request.user)
        from_date = self.request.query_params.get("from")
        to_date = self.request.query_params.get("to")
        txn_type = self.request.query_params.get("type")
        source = self.request.query_params.get("source")
        tag = self.request.query_params.get("tag")
        if from_date:
            qs = qs.filter(date__gte=from_date)
        if to_date:
            qs = qs.filter(date__lte=to_date)
        if txn_type:
            qs = qs.filter(type=txn_type)
        if source:
            qs = qs.filter(source=source)
        if tag:
            from django.contrib.contenttypes.models import ContentType

            from apps.tags.models import TagAttachment

            ct = ContentType.objects.get_for_model(Transaction)
            tagged_ids = TagAttachment.objects.filter(
                tag_id=tag, content_type=ct
            ).values_list("object_id", flat=True)
            qs = qs.filter(id__in=tagged_ids)
        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.deleted_at = timezone.now()
        instance.save()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get"], url_path="history")
    def history(self, request, pk=None):
        transaction = self.get_object()
        historical_records = transaction.history.all().order_by("-history_date")
        serializer = HistoricalTransactionSerializer(historical_records, many=True)
        return Response(serializer.data)
