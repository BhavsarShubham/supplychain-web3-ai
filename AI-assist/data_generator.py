"""
Synthetic supply-chain dataset generator for:
1. Demand forecasting
2. Delivery delay prediction
3. Status update anomaly / fraud detection
"""
from pathlib import Path
import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent / "data"


def generate_demand_data(n_samples: int = 2000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    month = rng.integers(1, 13, size=n_samples)
    day_of_week = rng.integers(0, 7, size=n_samples)
    avg_recent_demand = rng.uniform(50.0, 800.0, size=n_samples)
    unit_price = rng.uniform(10.0, 500.0, size=n_samples)
    promotion_active = rng.integers(0, 2, size=n_samples)

    seasonal_factor = 1.0 + 0.2 * np.sin((month - 1) * (2 * np.pi / 12))
    weekend_factor = np.where(day_of_week >= 5, 0.85, 1.05)
    promo_lift = np.where(promotion_active == 1, 1.25, 1.0)
    price_elasticity = np.clip(1.15 - (unit_price / 1500.0), 0.7, 1.15)
    noise = rng.normal(0.0, 18.0, size=n_samples)

    target_demand = np.maximum(
        5.0,
        avg_recent_demand * seasonal_factor * weekend_factor * promo_lift * price_elasticity + noise,
    )

    return pd.DataFrame(
        {
            "month": month,
            "day_of_week": day_of_week,
            "avg_recent_demand": np.round(avg_recent_demand, 2),
            "unit_price": np.round(unit_price, 2),
            "promotion_active": promotion_active,
            "target_demand": np.round(target_demand, 2),
        }
    )


def generate_delay_data(n_samples: int = 2000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed + 1)
    distance_km = rng.uniform(20.0, 5000.0, size=n_samples)
    custody_hops = rng.integers(1, 9, size=n_samples)
    carrier_load_pct = rng.uniform(20.0, 100.0, size=n_samples)
    weather_severity = rng.choice([0, 1, 2, 3], size=n_samples, p=[0.55, 0.25, 0.14, 0.06])
    customs_clearance = rng.integers(0, 2, size=n_samples)

    risk_logit = (
        -3.2
        + 0.00045 * distance_km
        + 0.28 * custody_hops
        + 0.025 * (carrier_load_pct - 50.0)
        + 0.85 * weather_severity
        + 0.9 * customs_clearance
    )
    prob_delay = 1.0 / (1.0 + np.exp(-risk_logit))
    is_delayed = (rng.uniform(0.0, 1.0, size=n_samples) < prob_delay).astype(int)

    return pd.DataFrame(
        {
            "distance_km": np.round(distance_km, 1),
            "custody_hops": custody_hops,
            "carrier_load_pct": np.round(carrier_load_pct, 1),
            "weather_severity": weather_severity,
            "customs_clearance": customs_clearance,
            "is_delayed": is_delayed,
        }
    )


def generate_anomaly_data(n_samples: int = 2000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed + 2)
    n_normal = int(n_samples * 0.95)
    n_anom = n_samples - n_normal

    # Normal supply chain transitions
    normal_df = pd.DataFrame(
        {
            "hours_since_last_update": np.round(rng.uniform(2.0, 72.0, size=n_normal), 2),
            "status_step_delta": rng.choice([1, 2], size=n_normal, p=[0.9, 0.1]),
            "custody_hops": rng.integers(1, 5, size=n_normal),
            "hour_of_day": rng.integers(6, 21, size=n_normal),
        }
    )

    # Anomalous/fraudulent patterns: instant jumps, excessive hops, odd hours
    anom_df = pd.DataFrame(
        {
            "hours_since_last_update": np.round(rng.uniform(0.0, 0.25, size=n_anom), 3),
            "status_step_delta": rng.integers(2, 5, size=n_anom),
            "custody_hops": rng.integers(6, 15, size=n_anom),
            "hour_of_day": rng.choice([0, 1, 2, 3, 4, 23], size=n_anom),
        }
    )

    combined = pd.concat([normal_df, anom_df], ignore_index=True)
    return combined.sample(frac=1.0, random_state=seed).reset_index(drop=True)


def generate_all_datasets() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    generate_demand_data().to_csv(DATA_DIR / "demand_data.csv", index=False)
    generate_delay_data().to_csv(DATA_DIR / "delay_data.csv", index=False)
    generate_anomaly_data().to_csv(DATA_DIR / "anomaly_data.csv", index=False)
    print(f"Generated synthetic datasets in {DATA_DIR}")


if __name__ == "__main__":
    generate_all_datasets()
