from django.db import models
from apps.products.models import Product


class InsightType(models.TextChoices):
    DEMAND_FORECAST = "DEMAND_FORECAST", "Demand Forecast"
    DELAY_PREDICTION = "DELAY_PREDICTION", "Delay Prediction"
    ANOMALY_DETECTION = "ANOMALY_DETECTION", "Anomaly Detection"


class AIInsightLog(models.Model):
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True, related_name="ai_insights")
    insight_type = models.CharField(max_length=30, choices=InsightType.choices, db_index=True)
    input_payload = models.JSONField()
    prediction_output = models.JSONField()
    model_version = models.CharField(max_length=50, default="v1.0.0")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "ai_insight_log"
        ordering = ["-created_at"]
