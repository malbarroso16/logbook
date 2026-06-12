from rest_framework import permissions, viewsets
from rest_framework import status as http_status
from rest_framework.response import Response

from apps.users.permissions import IsOwner

from .models import RecurringSchedule
from .serializers import RecurringScheduleSerializer


class RecurringScheduleViewSet(viewsets.ModelViewSet):
    serializer_class = RecurringScheduleSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def get_queryset(self):
        return RecurringSchedule.objects.filter(
            user=self.request.user, is_active=True
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.is_active = False
        instance.save()
        return Response(status=http_status.HTTP_204_NO_CONTENT)
