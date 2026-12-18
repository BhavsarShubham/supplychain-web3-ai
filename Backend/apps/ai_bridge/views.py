from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AIInsightLog
from .serializers import (
    AIInsightLogSerializer,
    AnomalyDetectionInputSerializer,
    DelayPredictionInputSerializer,
    DemandForecastInputSerializer,
)
from .services import AIBridgeService


class DemandForecastView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_scope = "ai_inference"

    def post(self, request):
        serializer = DemandForecastInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = AIBridgeService.forecast_demand(serializer.validated_data)
            return Response(result, status=status.HTTP_200_OK)
        except FileNotFoundError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class DelayPredictionView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_scope = "ai_inference"

    def post(self, request):
        serializer = DelayPredictionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = AIBridgeService.predict_delay(serializer.validated_data)
            return Response(result, status=status.HTTP_200_OK)
        except FileNotFoundError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class AnomalyDetectionView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_scope = "ai_inference"

    def post(self, request):
        serializer = AnomalyDetectionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = AIBridgeService.detect_anomaly(serializer.validated_data)
            return Response(result, status=status.HTTP_200_OK)
        except FileNotFoundError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class AIInsightHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        logs = AIInsightLog.objects.select_related("product").all()[:25]
        return Response(AIInsightLogSerializer(logs, many=True).data)
