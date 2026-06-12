from decimal import Decimal

from django.db.models import DecimalField, F, Q, Sum, Value
from django.db.models.functions import Coalesce
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.users.permissions import IsOwner

from .models import Budget, Notification
from .serializers import BudgetSerializer, NotificationSerializer


class BudgetViewSet(viewsets.ModelViewSet):
    serializer_class = BudgetSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def get_queryset(self):
        qs = Budget.objects.filter(user=self.request.user)
        month = self.request.query_params.get("month")
        if month:
            qs = qs.filter(month=month)
        # Annotate with live spend from DB — no Python-level aggregation
        return qs.annotate(
            spent=Coalesce(
                Sum(
                    "category__transactions__amount",
                    filter=Q(
                        category__transactions__user=self.request.user,
                        category__transactions__type="expense",
                        category__transactions__deleted_at__isnull=True,
                        category__transactions__date__year=F("month__year"),
                        category__transactions__date__month=F("month__month"),
                    ),
                ),
                Value(Decimal("0"), output_field=DecimalField()),
                output_field=DecimalField(),
            ),
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class NotificationViewSet(viewsets.GenericViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Notification.objects.filter(user=self.request.user).order_by("-created_at")
        is_read = self.request.query_params.get("is_read")
        if is_read is not None:
            qs = qs.filter(is_read=is_read.lower() == "true")
        return qs

    def list(self, request):
        return Response(self.get_serializer(self.get_queryset(), many=True).data)

    @action(detail=True, methods=["patch"], url_path="read")
    def mark_read(self, request, pk=None):
        notif = self.get_queryset().get(pk=pk)
        notif.is_read = True
        notif.save()
        return Response(self.get_serializer(notif).data)

    @action(detail=False, methods=["post"], url_path="read-all")
    def mark_all_read(self, request):
        self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({"detail": "All notifications marked as read."})
