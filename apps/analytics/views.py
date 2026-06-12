from decimal import Decimal

from django.db.models import Sum
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.transactions.models import Transaction


class SummaryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from_date = request.query_params.get("from")
        to_date = request.query_params.get("to")

        qs = Transaction.objects.filter(user=request.user)
        if from_date:
            qs = qs.filter(date__gte=from_date)
        if to_date:
            qs = qs.filter(date__lte=to_date)

        income = qs.filter(type="income").aggregate(t=Sum("amount"))["t"] or Decimal("0")
        expenses = qs.filter(type="expense").aggregate(t=Sum("amount"))["t"] or Decimal("0")

        return Response(
            {
                "from": from_date,
                "to": to_date,
                "total_income": income,
                "total_expenses": expenses,
                "net": income - expenses,
            }
        )


class ByCategoryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from django.db.models import F

        from_date = request.query_params.get("from")
        to_date = request.query_params.get("to")
        txn_type = request.query_params.get("type", "expense")

        qs = Transaction.objects.filter(user=request.user, type=txn_type)
        if from_date:
            qs = qs.filter(date__gte=from_date)
        if to_date:
            qs = qs.filter(date__lte=to_date)

        results = (
            qs.values(category_name=F("category__name"))
            .annotate(total=Sum("amount"))
            .order_by("-total")
        )

        return Response(
            {
                "from": from_date,
                "to": to_date,
                "type": txn_type,
                "results": list(results),
            }
        )


class ByMonthView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from django.db.models.functions import TruncMonth

        txn_type = request.query_params.get("type", "expense")

        results = (
            Transaction.objects.filter(user=request.user, type=txn_type)
            .annotate(month=TruncMonth("date"))
            .values("month")
            .annotate(total=Sum("amount"))
            .order_by("month")
        )

        return Response(
            {
                "type": txn_type,
                "results": [
                    {"month": r["month"].strftime("%Y-%m"), "total": r["total"]}
                    for r in results
                ],
            }
        )


class ByTagView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from django.contrib.contenttypes.models import ContentType

        from apps.tags.models import Tag, TagAttachment

        from_date = request.query_params.get("from")
        to_date = request.query_params.get("to")

        txn_ct = ContentType.objects.get_for_model(Transaction)
        results = []
        for tag in Tag.objects.filter(user=request.user):
            tag_txn_ids = TagAttachment.objects.filter(
                tag=tag, content_type=txn_ct
            ).values_list("object_id", flat=True)
            qs = Transaction.objects.filter(
                user=request.user, id__in=tag_txn_ids, type="expense"
            )
            if from_date:
                qs = qs.filter(date__gte=from_date)
            if to_date:
                qs = qs.filter(date__lte=to_date)
            total = qs.aggregate(total=Sum("amount"))["total"] or Decimal("0")
            if total > 0:
                results.append({"tag": tag.name, "total": total})
        results.sort(key=lambda x: x["total"], reverse=True)
        return Response({"from": from_date, "to": to_date, "results": results})
