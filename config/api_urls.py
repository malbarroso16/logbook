from django.urls import include, path

urlpatterns = [
    path("", include("apps.users.urls")),
    path("", include("apps.transactions.urls")),
    path("", include("apps.budgets.urls")),
    path("", include("apps.recurring.urls")),
    path("", include("apps.reports.urls")),
    path("", include("apps.imports.urls")),
    path("", include("apps.tags.urls")),
    path("", include("apps.analytics.urls")),
]
