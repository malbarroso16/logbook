import os

from django.http import FileResponse
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.users.permissions import IsOwner

from .models import Report
from .serializers import ReportSerializer
from .tasks import generate_monthly_report


class ReportViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ReportSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def get_queryset(self):
        return Report.objects.filter(user=self.request.user).order_by("-created_at")

    @action(detail=False, methods=["post"], url_path="generate")
    def generate(self, request):
        month = request.data.get("month")
        if not month:
            return Response({"error": "month is required (YYYY-MM-DD)"}, status=400)
        report = Report.objects.create(user=request.user, month=month)
        generate_monthly_report.delay(str(report.id))
        return Response({"report_id": str(report.id), "status": "pending"}, status=202)

    @action(detail=True, methods=["get"], url_path="download")
    def download(self, request, pk=None):
        report = self.get_object()
        if report.status != Report.STATUS_COMPLETE or not report.file_path:
            return Response({"error": "Report not ready"}, status=400)
        if not os.path.exists(report.file_path):
            return Response({"error": "File not found on disk"}, status=404)
        return FileResponse(open(report.file_path, "rb"), content_type="application/pdf")
