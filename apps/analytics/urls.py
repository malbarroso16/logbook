from django.urls import path

from .views import ByCategoryView, ByMonthView, ByTagView, SummaryView

urlpatterns = [
    path("analytics/summary", SummaryView.as_view()),
    path("analytics/by-category", ByCategoryView.as_view()),
    path("analytics/by-month", ByMonthView.as_view()),
    path("analytics/by-tag", ByTagView.as_view()),
]
