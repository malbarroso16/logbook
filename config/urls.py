import redis as redis_client
from decouple import config
from django.contrib import admin
from django.db import connection
from django.http import JsonResponse
from django.urls import include, path


def health_check(request):
    try:
        connection.ensure_connection()
        db_status = "connected"
    except Exception:
        db_status = "error"

    try:
        r = redis_client.from_url(config("CELERY_BROKER_URL", default="redis://redis:6379/1"))
        r.ping()
        redis_status = "connected"
    except Exception:
        redis_status = "error"

    status = "ok" if db_status == "connected" and redis_status == "connected" else "degraded"
    return JsonResponse({"status": status, "db": db_status, "redis": redis_status})


urlpatterns = [
    path("admin-logbook/", admin.site.urls),
    path("api/v1/health", health_check),
    path("api/v1/", include("config.api_urls")),
]
