"""Empty and broken inputs: each gives a logged error event and a clear outcome, no traceback."""
import datetime
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.fakes import models
import config
import features
import history
import logger
import run_pipeline
from flowlog import FlowLog
from temperature import ModelLoadError, TemperatureModel


def events(path):
    return [json.loads(l) for l in open(path) if l.strip()]


class Inputs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.log_path = f"{self.tmp.name}/flow.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def test_empty_history_file(self):
        p = Path(self.tmp.name) / "empty.csv"
        p.write_text("Date_Time,Humidity_Percent,Pressure_hPa\n")
        log = FlowLog("weather", self.log_path)
        df = history.load_history(str(p), log=log, trace="p-000001")
        log.close()
        self.assertTrue(df.empty)
        self.assertEqual(history.latest_inputs(df)[1:], (config.FALLBACK_HUMIDITY, config.FALLBACK_PRESSURE))
        self.assertEqual(events(self.log_path)[-1]["event"], "history_unavailable")

    def test_broken_history_missing_column(self):
        p = Path(self.tmp.name) / "bad.csv"
        p.write_text("Date,average humidity(%)\n2026-01-01,70\n")     # the pre-Dec-2025 header
        log = FlowLog("weather", self.log_path)
        df = history.load_history(str(p), log=log, trace="p-000001")
        log.close()
        self.assertTrue(df.empty)
        self.assertIn("missing columns", events(self.log_path)[-1]["error"])

    def test_missing_model_files_exit_1(self):
        code = run_pipeline.main(["--models", self.tmp.name, "--log", self.log_path, "--out", self.tmp.name])
        self.assertEqual(code, 1)
        ev = [e["event"] for e in events(self.log_path)]
        self.assertEqual(ev, ["app_started", "model_load_failed", "run_ended"])

    def test_model_load_error_type(self):
        with self.assertRaises(ModelLoadError):
            TemperatureModel.load(Path(self.tmp.name))

    def test_humidity_out_of_range(self):
        with self.assertRaises(ValueError):
            features.lstm_row(datetime.date(2026, 5, 4), 140)

    def test_logger_without_token_exits_1(self):
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(config, "FLOW_LOG", self.log_path):
            self.assertEqual(logger.main(), 1)
        self.assertEqual(events(self.log_path)[-1]["event"], "hf_token_missing")

    def test_logger_fetch_failure_returns_empty(self):
        with mock.patch("logger.requests.get", side_effect=TimeoutError("timed out")):
            log = FlowLog("weather-logger", self.log_path)
            df = logger.fetch_days(datetime.date(2026, 5, 3), datetime.date(2026, 5, 3), log, "d-000001")
            log.close()
        self.assertTrue(df.empty)
        self.assertEqual(events(self.log_path)[-1]["event"], "fetch_failed")


if __name__ == "__main__":
    unittest.main()
