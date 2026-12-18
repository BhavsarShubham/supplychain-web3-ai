from django.core.cache import cache
from django.db.models import Count, Q
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.blockchain_indexer.services import BlockchainIndexerService
from .models import CustodyTransfer, Product, ProductStatus, StatusEvent
from .serializers import ProductDetailSerializer, ProductListSerializer


class ProductListView(generics.ListAPIView):
    """Paginated & filterable product list backed by PostgreSQL indexes."""
    serializer_class = ProductListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Product.objects.all()
        params = self.request.query_params

        status_filter = params.get("status")
        if status_filter and status_filter in ProductStatus.values:
            qs = qs.filter(status=status_filter)

        owner = params.get("owner")
        if owner:
            qs = qs.filter(current_owner_address=owner.lower().strip())

        manufacturer = params.get("manufacturer")
        if manufacturer:
            qs = qs.filter(manufacturer_address=manufacturer.lower().strip())

        search = params.get("search")
        if search:
            term = search.strip()
            qs = qs.filter(
                Q(sku__icontains=term)
                | Q(name__icontains=term)
                | Q(batch_number__icontains=term)
            )
        return qs


class ProductDetailView(generics.RetrieveAPIView):
    """Product detail with prefetched status and custody timeline."""
    serializer_class = ProductDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "onchain_id"

    def get_queryset(self):
        return Product.objects.prefetch_related("status_events", "custody_transfers")


class ProductVerifyView(APIView):
    """Publicly verifies product authenticity against both PostgreSQL and on-chain state."""
    permission_classes = [AllowAny]

    def get(self, request, onchain_id: int):
        product = Product.objects.filter(onchain_id=onchain_id).first()
        onchain_result = BlockchainIndexerService().verify_onchain(onchain_id)

        if not product and not onchain_result.get("is_authentic"):
            return Response(
                {"is_authentic": False, "detail": "Product not found on-chain or in index."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            {
                "is_authentic": bool(onchain_result.get("is_authentic", product is not None)),
                "onchain": onchain_result,
                "indexed": ProductListSerializer(product).data if product else None,
            }
        )


class DashboardStatsView(APIView):
    """Aggregated supply chain KPIs cached briefly to keep dashboard fast."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cache_key = "dashboard_stats_v1"
        cached = cache.get(cache_key)
        if cached is not None:
            return Response(cached)

        status_counts = {
            row["status"]: row["count"]
            for row in Product.objects.values("status").annotate(count=Count("id"))
        }
        data = {
            "total_products": Product.objects.count(),
            "total_transfers": CustodyTransfer.objects.count(),
            "total_status_events": StatusEvent.objects.count(),
            "anomalous_events": StatusEvent.objects.filter(is_anomalous=True).count(),
            "by_status": {
                "MANUFACTURED": status_counts.get("MANUFACTURED", 0),
                "SHIPPED": status_counts.get("SHIPPED", 0),
                "IN_TRANSIT": status_counts.get("IN_TRANSIT", 0),
                "DELIVERED": status_counts.get("DELIVERED", 0),
            },
        }
        cache.set(cache_key, data, timeout=15)
        return Response(data)
