from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import BudgetViewSet, NotificationViewSet

router = DefaultRouter()
router.register(r"budgets", BudgetViewSet, basename="budget")
router.register(r"notifications", NotificationViewSet, basename="notification")

urlpatterns = [path("", include(router.urls))]
