"""
Inference API for the Django backend (`apps/ai_bridge`).
Loads trained scikit-learn artifacts lazily and caches them in memory.
"""
from functools import lru_cache
from pathlib import Path
import joblib
import pandas as pd

MODELS_DIR = Path(__file__).resolve().parent / "models"
MODEL_VERSION = "v1.0.0"


@lru_cache(maxsize=3)
def _load_model(filename: str):
    path = MODELS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(
            f"Trained model '{path}' not found. Run 'python train.py' inside AI-assist/ first."
        )
    return joblib.load(path)


def predict_demand(
    month: int,
    day_of_week: int,
    avg_recent_demand: float,
    unit_price: float,
    promotion_active: int = 0,
) -> dict:
    model = _load_model("demand_model.joblib")
    df = pd.DataFrame(
        [
            {
                "month": int(month),
                "day_of_week": int(day_of_week),
                "avg_recent_demand": float(avg_recent_demand),
                "unit_price": float(unit_price),
                "promotion_active": int(promotion_active),
            }
        ]
    )
    forecast = float(model.predict(df)[0])
    return {
        "predicted_demand_units": round(max(0.0, forecast), 2),
        "confidence_band": {
            "low": round(max(0.0, forecast * 0.9), 2),
            "high": round(forecast * 1.1, 2),
        },
        "model_version": MODEL_VERSION,
    }


def predict_delay(
    distance_km: float,
    custody_hops: int,
    carrier_load_pct: float,
    weather_severity: int,
    customs_clearance: int = 0,
) -> dict:
    model = _load_model("delay_model.joblib")
    df = pd.DataFrame(
        [
            {
                "distance_km": float(distance_km),
                "custody_hops": int(custody_hops),
                "carrier_load_pct": float(carrier_load_pct),
                "weather_severity": int(weather_severity),
                "customs_clearance": int(customs_clearance),
            }
        ]
    )
    prob = float(model.predict_proba(df)[0][1])
    risk_level = "HIGH" if prob >= 0.65 else ("MEDIUM" if prob >= 0.35 else "LOW")
    return {
        "delay_probability": round(prob, 4),
        "is_delay_likely": prob >= 0.5,
        "risk_level": risk_level,
        "model_version": MODEL_VERSION,
    }


def detect_anomaly(
    hours_since_last_update: float,
    status_step_delta: int,
    custody_hops: int,
    hour_of_day: int,
) -> dict:
    pipeline = _load_model("anomaly_model.joblib")
    df = pd.DataFrame(
        [
            {
                "hours_since_last_update": float(hours_since_last_update),
                "status_step_delta": int(status_step_delta),
                "custody_hops": int(custody_hops),
                "hour_of_day": int(hour_of_day),
            }
        ]
    )
    pred = int(pipeline.predict(df)[0])  # -1 = anomaly, 1 = normal
    raw_score = float(pipeline.decision_function(df)[0])
    # Convert decision_function into a 0..1 risk score (higher = more anomalous)
    anomaly_score = round(max(0.0, min(1.0, 0.5 - raw_score)), 4)
    return {
        "is_anomaly": pred == -1,
        "anomaly_score": anomaly_score,
        "severity": "CRITICAL" if pred == -1 and anomaly_score >= 0.6 else ("WARNING" if pred == -1 else "NORMAL"),
        "model_version": MODEL_VERSION,
    }
