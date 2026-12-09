"""Every tunable value in one place, each with the reason it has this value.

Block IDs (B1..B8) are defined in docs/02-architecture.md.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# --- B1 Sensor node (Raspberry Pi + DHT11 + BMP280) --------------------------------
# Not in code yet (FN12). When src/sensors.py is added, it writes K1 rows in the same
# shape as B2's Open-Meteo rows, so B3 onwards doesn't change.

# --- B2 Daily logger --------------------------------------------------------
# Bangalore city centre. The IMD training data is a grid cell at (12.5, 77.5);
# Open-Meteo is queried at the city centre instead (finding FN9).
CITY_LAT = 12.9716
CITY_LON = 77.5946
TIMEZONE = "Asia/Kolkata"            # so "yesterday" is an Indian calendar day
HF_DATASET_REPO = "Shivansh1969/pi-sensor-log"
HF_FILENAME = "weather_data.csv"
BACKFILL_DAYS = 30                   # first run fills exactly what B3 shows (HISTORY_DAYS)
HTTP_TIMEOUT_S = 20                  # as-is had no timeout, so a hung API hung the Action (FN6)

# --- B3 History loader --------------------------------------------------------
# Local snapshot first, so the pipeline runs offline and in tests; the hf:// URL
# is what the deployed dashboard reads.
HISTORY_SOURCE = os.getenv("WEATHER_HISTORY", str(ROOT / "data/input/weather_data.csv"))
HISTORY_DAYS = 30                    # the chart shows one month of context
# Used only when history can't be read. 1009 hPa is a sea-level value; the
# logged values are surface pressure, about 913 hPa in Bangalore (FN3).
FALLBACK_HUMIDITY = 70.0
FALLBACK_PRESSURE = 1009.0

# --- B4 Feature builder -------------------------------------------------------
DAYS_PER_YEAR = 365.25               # keeps day 1 and day 366 next to each other on the circle

# --- B5 LSTM / B6 SVM model files ----------------------------------------------
MODEL_DIR = Path(os.getenv("WEATHER_MODELS", str(ROOT / "models")))
LSTM_MODEL = "saved_model.keras"
LSTM_SCALER_X = "scaler_X.pkl"
LSTM_SCALER_Y = "scaler_y.pkl"
SVM_MODEL = "svm_model.joblib"
SVM_SCALER = "scaler.joblib"

# --- B7 Dashboard / forecaster --------------------------------------------------
FORECAST_DAYS = 7
# The as-is forecast has no future inputs, so it random-walks humidity and
# pressure by these amounts per day (FN2). Kept to reproduce the as-is.
HUMIDITY_STEP = 2.0
PRESSURE_STEP = 1.0
RAIN_THRESHOLD = 0.5                 # SVC.predict's own boundary; not tuned (ADR-003)
HOT_C = 30                           # suggestion bands, from the original code; not from a source
MILD_C = 20

# --- B8 Telemetry ---------------------------------------------------------------
APP_NAME = "weather"
FLOW_LOG = str(ROOT / "logs/flow.jsonl")
