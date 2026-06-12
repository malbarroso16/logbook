from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from apps.users.permissions import IsOwner

from .models import ImportJob
from .serializers import ImportJobSerializer
from .tasks import process_csv_import

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


class ImportJobViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ImportJobSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def get_queryset(self):
        return ImportJob.objects.filter(user=self.request.user).order_by("-created_at")

    @action(
        detail=False, methods=["post"], url_path="csv", parser_classes=[MultiPartParser]
    )
    def upload_csv(self, request):
        csv_file = request.FILES.get("file")
        if not csv_file:
            return Response({"error": "No file provided"}, status=400)
        if csv_file.size > MAX_UPLOAD_BYTES:
            return Response({"error": "File exceeds 10MB limit"}, status=400)
        job = ImportJob.objects.create(user=request.user, csv_file=csv_file)
        process_csv_import.delay(str(job.id))
        return Response({"job_id": str(job.id), "status": "pending"}, status=202)

    @action(detail=True, methods=["get"], url_path="result")
    def result(self, request, pk=None):
        return Response(ImportJobSerializer(self.get_object()).data)
