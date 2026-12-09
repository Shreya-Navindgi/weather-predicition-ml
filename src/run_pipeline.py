"""Headless run of the dashboard flow (B3 -> B4 -> B5 -> B6 -> B7) with no UI.

Writes the forecast to data/output/ and every step to logs/flow.jsonl. Used for the flow
log sample, for timing, and on a Raspberry Pi with no browser.

    python src/run_pipeline.py                         # predict the day after the last logged day
    python src/run_pipeline.py --date 2026-05-04 --humidity 60 --pressure 911
"""
import argparse
import csv
import datetime
import sys
import time
from datetime import timedelta
from pathlib import Path

import config
import forecast
from flowlog import FlowLog
from history import latest_inputs, load_history
from rain import RainModel
from temperature import ModelLoadError, TemperatureModel


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--date", type=datetime.date.fromisoformat)
    ap.add_argument("--humidity", type=float)
    ap.add_argument("--pressure", type=float)
    ap.add_argument("--history", default=config.HISTORY_SOURCE)
    ap.add_argument("--models", type=Path, default=config.MODEL_DIR)
    ap.add_argument("--out", type=Path, default=config.ROOT / "data/output")
    ap.add_argument("--seed", type=int, help="fix the 7-day random walk so two runs match (FN2)")
    ap.add_argument("--log", default=config.FLOW_LOG)
    a = ap.parse_args(argv)

    import random
    rng = random.Random(a.seed)
    log = FlowLog(app=config.APP_NAME, path=a.log)
    started = time.perf_counter()

    s = log.new_trace("s")
    log.event(s, "B7", 1, "app_started", {"seed": a.seed})
    try:
        tmodel = TemperatureModel.load(a.models, log, s)
        rmodel = RainModel.load(a.models, log, s)
    except ModelLoadError as e:
        print(f"error: could not load the models from {a.models}: {e}", file=sys.stderr)
        log.event(s, "B8", 2, "run_ended", {"exit": 1}, duration_ms=(time.perf_counter() - started) * 1000)
        log.close()
        return 1                       # non-zero, so a scheduler sees the failure

    p = log.new_trace("p")
    history = load_history(a.history, log=log, trace=p)
    last_date, hum, press = latest_inputs(history)
    date = a.date or ((last_date or datetime.date.today()) + timedelta(days=1))
    hum = a.humidity if a.humidity is not None else hum
    press = a.pressure if a.pressure is not None else press

    today = forecast.predict_day(date, hum, press, tmodel, rmodel, log, p)
    past = forecast.history_curve(history, tmodel, rmodel, log, p) if not history.empty else []
    week = forecast.forecast_week(date, hum, press, tmodel, rmodel, rng=rng, log=log, trace=p)

    a.out.mkdir(parents=True, exist_ok=True)
    out_file = a.out / f"forecast_{date.isoformat()}.csv"
    with open(out_file, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kind", "date", "max_temp", "min_temp", "avg_temp", "rain", "p_rain"])  # contract K9
        for kind, rows in (("today", [today]), ("model_past", past), ("forecast", week)):
            for d in rows:
                w.writerow([kind, d["date"].isoformat(), f"{d['max_temp']:.2f}", f"{d['min_temp']:.2f}",
                            f"{d['avg_temp']:.2f}", d["rain"], f"{d['p_rain']:.3f}"])
    log.event(p, "B7", 6, "output_written", {"rows": 1 + len(past) + len(week)})
    log.event(p, "B8", 2, "run_ended", {"exit": 0, "days_predicted": 1 + len(past) + len(week)},
              duration_ms=(time.perf_counter() - started) * 1000)
    log.close()
    print(f"{date}: {today['avg_temp']:.1f} °C (min {today['min_temp']:.1f}, max {today['max_temp']:.1f}), "
          f"rain {'likely' if today['rain'] else 'unlikely'} (p={today['p_rain']:.2f}) -> {out_file}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
