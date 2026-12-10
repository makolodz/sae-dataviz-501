from django.db import connection
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from brfss.store import get_store


@require_GET
def index(request: HttpRequest) -> HttpResponse:
    return render(request, "core/index.html")


@require_GET
def healthz(request: HttpRequest) -> JsonResponse:
    """Sonde de santé : l'application répond, la base et les données BRFSS sont lisibles."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        return JsonResponse({"status": "error", "database": "unavailable"}, status=503)
    try:
        get_store().row_count()
    except Exception:
        return JsonResponse({"status": "error", "data": "unavailable"}, status=503)
    return JsonResponse({"status": "ok"})
