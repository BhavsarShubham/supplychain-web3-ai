from rest_framework import serializers
from .models import AIInsightLog


class DemandForecastInputSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(required=False, allow_null=True)
    month = serializers.IntegerField(min_value=1, max_value=12)
    day_of_week = serializers.IntegerField(min_value=0, max_value=6)
    avg_recent_demand = serializers.FloatField(min_value=0.0, max_value=1_000_000.0)
    unit_price = serializers.FloatField(min_value=0.01, max_value=1_000_000.0)
    promotion_active = serializers.BooleanField(default=False)


class DelayPredictionInputSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(required=False, allow_null=True)
    distance_km = serializers.FloatField(min_value=1.0, max_value=30_000.0)
    custody_hops = serializers.IntegerField(min_value=1, max_value=20)
    carrier_load_pct = serializers.FloatField(min_value=0.0, max_value=100.0)
    weather_severity = serializers.IntegerField(min_value=0, max_value=3)
    customs_clearance = serializers.BooleanField(default=False)


class AnomalyDetectionInputSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(required=False, allow_null=True)
    hours_since_last_update = serializers.FloatField(min_value=0.0, max_value=10_000.0)
    status_step_delta = serializers.IntegerField(min_value=0, max_value=5)
    custody_hops = serializers.IntegerField(min_value=0, max_value=50)
    hour_of_day = serializers.IntegerField(min_value=0, max_value=23)


class AIInsightLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIInsightLog
        fields = ["id", "product_id", "insight_type", "input_payload", "prediction_output", "model_version", "created_at"]
