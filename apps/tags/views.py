from django.db import IntegrityError
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.users.permissions import IsOwner

from .models import Tag, TagAttachment
from .serializers import TagAttachmentSerializer, TagSerializer


class TagViewSet(viewsets.ModelViewSet):
    serializer_class = TagSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwner]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        return Tag.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.attachments.all().delete()
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"], url_path="attach")
    def attach(self, request, pk=None):
        tag = self.get_object()
        s = TagAttachmentSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        try:
            att = TagAttachment.objects.create(
                tag=tag,
                content_type=d["content_type_obj"],
                object_id=d["object_id"],
            )
            return Response({"id": str(att.id)}, status=status.HTTP_201_CREATED)
        except IntegrityError:
            return Response({"error": "Already attached."}, status=409)

    @action(detail=True, methods=["delete"], url_path="detach")
    def detach(self, request, pk=None):
        tag = self.get_object()
        s = TagAttachmentSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        deleted, _ = TagAttachment.objects.filter(
            tag=tag,
            content_type=d["content_type_obj"],
            object_id=d["object_id"],
        ).delete()
        if not deleted:
            return Response({"error": "Not found."}, status=404)
        return Response(status=status.HTTP_204_NO_CONTENT)
