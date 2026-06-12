from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import RecurringScheduleViewSet

router = DefaultRouter()
router.register(r"recurring", RecurringScheduleViewSet, basename="recurring")

urlpatterns = [path("", include(router.urls))]
