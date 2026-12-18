"""
Trains and persists scikit-learn models for:
1. Demand forecasting (RandomForestRegressor)
2. Delivery delay prediction (RandomForestClassifier)
3. Status update anomaly detection (IsolationForest + StandardScaler pipeline)
"""
from pathlib import Path
import joblib
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, mean_absolute_error, r2_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from data_generator import DATA_DIR, generate_all_datasets

MODELS_DIR = Path(__file__).resolve().parent / "models"


def train_demand_model() -> None:
    df = pd.read_csv(DATA_DIR / "demand_data.csv")
    features = ["month", "day_of_week", "avg_recent_demand", "unit_price", "promotion_active"]
    X, y = df[features], df["target_demand"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    model = RandomForestRegressor(n_estimators=120, max_depth=12, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    print(f"[Demand] MAE={mean_absolute_error(y_test, preds):.2f}, R2={r2_score(y_test, preds):.3f}")
    joblib.dump(model, MODELS_DIR / "demand_model.joblib")


def train_delay_model() -> None:
    df = pd.read_csv(DATA_DIR / "delay_data.csv")
    features = ["distance_km", "custody_hops", "carrier_load_pct", "weather_severity", "customs_clearance"]
    X, y = df[features], df["is_delayed"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    model = RandomForestClassifier(n_estimators=120, max_depth=10, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)

    probs = model.predict_proba(X_test)[:, 1]
    preds = (probs >= 0.5).astype(int)
    print(f"[Delay] Accuracy={accuracy_score(y_test, preds):.3f}, ROC-AUC={roc_auc_score(y_test, probs):.3f}")
    joblib.dump(model, MODELS_DIR / "delay_model.joblib")


def train_anomaly_model() -> None:
    df = pd.read_csv(DATA_DIR / "anomaly_data.csv")
    features = ["hours_since_last_update", "status_step_delta", "custody_hops", "hour_of_day"]
    X = df[features]

    pipeline = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("detector", IsolationForest(n_estimators=120, contamination=0.05, random_state=42)),
        ]
    )
    pipeline.fit(X)
    preds = pipeline.predict(X)
    anomaly_rate = (preds == -1).mean() * 100.0
    print(f"[Anomaly] Flagged rate on training set={anomaly_rate:.2f}%")
    joblib.dump(pipeline, MODELS_DIR / "anomaly_model.joblib")


def main() -> None:
    if not (DATA_DIR / "demand_data.csv").exists():
        generate_all_datasets()
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    train_demand_model()
    train_delay_model()
    train_anomaly_model()
    print(f"Saved all trained models to {MODELS_DIR}")


if __name__ == "__main__":
    main()
