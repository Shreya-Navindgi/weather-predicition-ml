"""B3 History loader: read the logged daily humidity and pressure, return the last N days.

As-is: original/dashboard_app.py lines 42-59 (get_historical_data).
"""
import pandas as pd

import config

REQUIRED = ["Date_Time", "Humidity_Percent", "Pressure_hPa"]   # contract K2


class HistoryError(Exception):
    pass


def load_history(source=None, days=config.HISTORY_DAYS, log=None, trace=None):
    """B3 steps 1-3. Returns a DataFrame (K3) or an empty one when history is unavailable."""
    source = source or config.HISTORY_SOURCE
    t = log.timer() if log else None
    try:
        # B3.1 read the CSV. Works for a local path and for hf://datasets/... (needs huggingface_hub).
        df = pd.read_csv(source)
        missing = [c for c in REQUIRED if c not in df.columns]
        if missing:
            raise HistoryError(f"missing columns {missing}")
        if df.empty:
            raise HistoryError("no rows")
        # B3.2 sort by date and keep the last `days` rows. Sorting matters: the logger
        # appends, but a manual backfill could append out of order.
        df["Date"] = pd.to_datetime(df["Date_Time"]).dt.date
        df = df.sort_values("Date").tail(days).copy()
        if log:
            log.event(trace, "B3", 2, "history_loaded",
                      {"rows": len(df), "first": str(df["Date"].iloc[0]), "last": str(df["Date"].iloc[-1])},
                      duration_ms=t())
        return df
    except Exception as e:  # B3.3: the dashboard must still open, with fallback inputs
        if log:
            log.event(trace, "B3", 3, "history_unavailable", {"rows": 0},
                      duration_ms=t(), error=f"{type(e).__name__}: {e}")
        return pd.DataFrame()


def latest_inputs(history):
    """Last known date, humidity and pressure, or the fallbacks when history is empty."""
    if history.empty:
        return None, config.FALLBACK_HUMIDITY, config.FALLBACK_PRESSURE
    last = history.iloc[-1]
    return last["Date"], float(last["Humidity_Percent"]), float(last["Pressure_hPa"])
