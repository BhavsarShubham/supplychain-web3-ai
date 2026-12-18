from django.conf import settings
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import IndexerCheckpoint
from .services import BlockchainIndexerService


class IndexerSyncView(APIView):
    """Triggers an immediate on-demand sync of contract events after a frontend tx."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        result = BlockchainIndexerService().sync_events()
        return Response(result)


class IndexerStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cp = IndexerCheckpoint.objects.filter(contract_address=settings.CONTRACT_ADDRESS.lower()).first()
        return Response(
            {
                "contract_address": settings.CONTRACT_ADDRESS,
                "chain_id": settings.CHAIN_ID,
                "last_indexed_block": cp.last_indexed_block if cp else 0,
                "updated_at": cp.updated_at if cp else None,
            }
        )
