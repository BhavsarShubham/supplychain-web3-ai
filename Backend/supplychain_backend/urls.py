from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def health_check(_request):
    return JsonResponse({"status": "ok", "service": "supplychain-backend"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="health-check"),
    path("api/auth/", include("apps.wallet_auth.urls")),
    path("api/products/", include("apps.products.urls")),
    path("api/indexer/", include("apps.blockchain_indexer.urls")),
    path("api/ai/", include("apps.ai_bridge.urls")),
]
