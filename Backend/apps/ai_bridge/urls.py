from django.urls import path
from .views import (
    AIInsightHistoryView,
    AnomalyDetectionView,
    DelayPredictionView,
    DemandForecastView,
)

urlpatterns = [
    path("demand-forecast/", DemandForecastView.as_view(), name="ai-demand-forecast"),
    path("delay-prediction/", DelayPredictionView.as_view(), name="ai-delay-prediction"),
    path("anomaly-detection/", AnomalyDetectionView.as_view(), name="ai-anomaly-detection"),
    path("history/", AIInsightHistoryView.as_view(), name="ai-history"),
]
