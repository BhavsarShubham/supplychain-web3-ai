import sys
from django.conf import settings
from apps.products.models import Product
from .models import AIInsightLog, InsightType


def _load_ai_module():
    ai_path = settings.AI_ASSIST_PATH
    if ai_path not in sys.path:
        sys.path.insert(0, ai_path)
    import inference  # noqa: WPS433 (runtime import from AI-assist module)
    return inference


class AIBridgeService:
    """Bridges Django REST endpoints to the local AI-assist scikit-learn inference module."""

    @staticmethod
    def forecast_demand(payload: dict, log_to_db: bool = True) -> dict:
        mod = _load_ai_module()
        result = mod.predict_demand(
            month=payload["month"],
            day_of_week=payload["day_of_week"],
            avg_recent_demand=payload["avg_recent_demand"],
            unit_price=payload["unit_price"],
            promotion_active=int(payload.get("promotion_active", False)),
        )
        if log_to_db:
            AIBridgeService._log(InsightType.DEMAND_FORECAST, payload, result)
        return result

    @staticmethod
    def predict_delay(payload: dict, log_to_db: bool = True) -> dict:
        mod = _load_ai_module()
        result = mod.predict_delay(
            distance_km=payload["distance_km"],
            custody_hops=payload["custody_hops"],
            carrier_load_pct=payload["carrier_load_pct"],
            weather_severity=payload["weather_severity"],
            customs_clearance=int(payload.get("customs_clearance", False)),
        )
        if log_to_db:
            AIBridgeService._log(InsightType.DELAY_PREDICTION, payload, result)
        return result

    @staticmethod
    def detect_anomaly(payload: dict, log_to_db: bool = True) -> dict:
        mod = _load_ai_module()
        result = mod.detect_anomaly(
            hours_since_last_update=payload["hours_since_last_update"],
            status_step_delta=payload["status_step_delta"],
            custody_hops=payload["custody_hops"],
            hour_of_day=payload["hour_of_day"],
        )
        if log_to_db:
            AIBridgeService._log(InsightType.ANOMALY_DETECTION, payload, result)
        return result

    @staticmethod
    def _log(insight_type: str, payload: dict, result: dict) -> None:
        product = None
        pid = payload.get("product_id")
        if pid is not None:
            product = Product.objects.filter(onchain_id=pid).first()
        AIInsightLog.objects.create(
            product=product,
            insight_type=insight_type,
            input_payload=payload,
            prediction_output=result,
            model_version=result.get("model_version", "v1.0.0"),
        )
