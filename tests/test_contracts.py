"""One test per contract in docs/03-contracts.md. Run: python -m pytest tests"""
import csv
import datetime
import json
import tempfile
import unittest
from pathlib import Path

from tests.fakes import models
import features
import forecast
import history
import run_pipeline
from flowlog import FlowLog

ROOT = Path(__file__).resolve().parent.parent
D = datetime.date(2026, 5, 4)


class Contracts(unittest.TestCase):
    def test_k1_k2_logged_csv_columns(self):
        # K1 (logger rows) and K2 (the dataset file) share one header; B3 needs exactly these.
        with open(ROOT / "data/input/weather_data.csv") as f:
            header = next(csv.reader(f))
        self.assertEqual(header, history.REQUIRED)

    def test_k3_history_is_last_30_sorted(self):
        df = history.load_history(str(ROOT / "data/input/weather_data.csv"))
        self.assertEqual(len(df), 30)
        self.assertTrue(df["Date"].is_monotonic_increasing)
        self.assertEqual(str(df["Date"].iloc[-1]), "2026-05-03")

    def test_k4_lstm_row_shape(self):
        row = features.lstm_row(D, 60)
        self.assertEqual(row.shape, (1, 3))
        self.assertAlmostEqual(row[0, 0] ** 2 + row[0, 1] ** 2, 1.0)   # sin² + cos² = 1

    def test_k5_temperature_keys_and_order(self):
        t, _ = models()
        out = t.predict(features.lstm_row(D, 60))
        self.assertEqual(set(out), {"max_temp", "min_temp", "avg_temp"})
        self.assertGreaterEqual(out["max_temp"], out["min_temp"])
        self.assertAlmostEqual(out["avg_temp"], (out["max_temp"] + out["min_temp"]) / 2)

    def test_k6_svm_row_order(self):
        row = features.svm_row(D, 25.0, 60, 911.0)
        self.assertEqual(row.tolist(), [[124, 25.0, 60.0, 911.0]])    # day_of_year, avg_temp, humidity, pressure

    def test_k7_rain_output(self):
        _, r = models()
        out = r.predict(features.svm_row(D, 25.0, 60, 911.0))
        self.assertIn(out["rain"], (0, 1))
        self.assertTrue(0 <= out["p_rain"] <= 1)

    def test_k8_day_request_ranges(self):
        t, r = models()
        out = forecast.predict_day(D, 60, 911.0, t, r)
        self.assertEqual(set(out), {"date", "max_temp", "min_temp", "avg_temp", "rain", "p_rain"})
        with self.assertRaises(ValueError):
            forecast.predict_day(D, 60, 50.0, t, r)          # pressure in kPa, not hPa
        with self.assertRaises(TypeError):
            forecast.predict_day("2026-05-04", 60, 911.0, t, r)

    def test_k11_model_file_names(self):
        import config
        names = {config.LSTM_MODEL, config.LSTM_SCALER_X, config.LSTM_SCALER_Y, config.SVM_MODEL, config.SVM_SCALER}
        self.assertEqual(names, {"saved_model.keras", "scaler_X.pkl", "scaler_y.pkl",
                                 "svm_model.joblib", "scaler.joblib"})      # the names in the HF Space

    def test_k9_output_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            import unittest.mock as m
            with m.patch.object(run_pipeline, "TemperatureModel") as T, m.patch.object(run_pipeline, "RainModel") as R:
                t, r = models()
                T.load.return_value, R.load.return_value = t, r
                code = run_pipeline.main(["--out", tmp, "--log", f"{tmp}/flow.jsonl", "--seed", "1"])
            self.assertEqual(code, 0)
            rows = list(csv.DictReader(open(Path(tmp) / "forecast_2026-05-04.csv")))
        self.assertEqual(list(rows[0]), ["kind", "date", "max_temp", "min_temp", "avg_temp", "rain", "p_rain"])
        self.assertEqual([r["kind"] for r in rows].count("forecast"), 7)
        self.assertEqual([r["kind"] for r in rows].count("model_past"), 30)

    def test_k10_flow_line_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = FlowLog("weather", f"{tmp}/f.jsonl")
            log.event(log.new_trace("p"), "B6", 3, "rain_predicted", {"rain": 1, "p_rain": 0.55})
            log.close()
            row = json.loads(open(f"{tmp}/f.jsonl").readline())
        self.assertEqual(list(row), ["ts", "app", "run", "trace", "block", "step", "event",
                                     "counts", "duration_ms", "error"])

    def test_week_is_reproducible_with_a_seed(self):
        import random
        t, r = models()
        a = forecast.forecast_week(D, 60, 911, t, r, rng=random.Random(7))
        b = forecast.forecast_week(D, 60, 911, t, r, rng=random.Random(7))
        self.assertEqual([d["avg_temp"] for d in a], [d["avg_temp"] for d in b])


if __name__ == "__main__":
    unittest.main()
