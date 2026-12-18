import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import train  # noqa: E402
import inference  # noqa: E402


class AIInferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        train.main()

    def test_demand_prediction(self):
        res = inference.predict_demand(month=11, day_of_week=2, avg_recent_demand=300, unit_price=45.0, promotion_active=1)
        self.assertGreater(res["predicted_demand_units"], 0)
        self.assertIn("confidence_band", res)

    def test_delay_prediction(self):
        res = inference.predict_delay(distance_km=2500, custody_hops=5, carrier_load_pct=92, weather_severity=3, customs_clearance=1)
        self.assertGreaterEqual(res["delay_probability"], 0.0)
        self.assertLessEqual(res["delay_probability"], 1.0)
        self.assertIn(res["risk_level"], {"LOW", "MEDIUM", "HIGH"})

    def test_anomaly_detection(self):
        normal = inference.detect_anomaly(hours_since_last_update=24.0, status_step_delta=1, custody_hops=2, hour_of_day=14)
        suspicious = inference.detect_anomaly(hours_since_last_update=0.05, status_step_delta=4, custody_hops=12, hour_of_day=2)
        self.assertFalse(normal["is_anomaly"])
        self.assertTrue(suspicious["is_anomaly"])


if __name__ == "__main__":
    unittest.main()
