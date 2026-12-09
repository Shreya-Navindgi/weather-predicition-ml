"""B7 Dashboard logic without the UI: one day's forecast, the history curve, the 7-day
forecast and the suggestion. app.py (Streamlit) and run_pipeline.py (headless) both use it.

As-is: original/dashboard_app.py lines 62-93 (get_prediction), 96-114 (suggestions),
171-205 (history curve and 7-day loop).
"""
import random
from datetime import timedelta

import config
import features


def predict_day(date_obj, humidity, pressure, tmodel, rmodel, log=None, trace=None):
    """B7.2. One day: B4 builds inputs, B5 predicts temperature, B6 predicts rain.
    Returns K8. The SVM needs B5's avg_temp, so B5 must run before B6."""
    t = log.timer() if log else None
    x_t = features.lstm_row(date_obj, humidity)
    if log:
        log.event(trace, "B4", 2, "features_built", {"doy": features.day_of_year(date_obj),
                                                    "humidity": float(humidity)})
    temp = tmodel.predict(x_t, log, trace)
    x_r = features.svm_row(date_obj, temp["avg_temp"], humidity, pressure)
    if log:
        log.event(trace, "B4", 3, "features_built", {"doy": features.day_of_year(date_obj),
                                                    "pressure": float(pressure)})
    rain = rmodel.predict(x_r, log, trace)
    out = {"date": date_obj, **temp, **rain}
    if log:
        log.event(trace, "B7", 2, "day_forecast",
                  {"date": str(date_obj), "avg_temp": round(temp["avg_temp"], 2),
                   "p_rain": round(rain["p_rain"], 3)}, duration_ms=t())
    return out


def history_curve(history, tmodel, rmodel, log=None, trace=None):
    """B7.3. Runs the models on each past day. These are the model's own outputs, not
    measured temperatures: the logger never stores temperature (FN5)."""
    t = log.timer() if log else None
    rows = [predict_day(r["Date"], r["Humidity_Percent"], r["Pressure_hPa"], tmodel, rmodel)
            for _, r in history.iterrows()]
    if log:
        log.event(trace, "B7", 3, "history_curve", {"days": len(rows)}, duration_ms=t())
    return rows


def forecast_week(start, humidity, pressure, tmodel, rmodel, rng=random, log=None, trace=None):
    """B7.4. FORECAST_DAYS days from `start`. There are no future readings, so humidity
    and pressure take a random step each day (FN2): reloading the page changes the answer."""
    t = log.timer() if log else None
    out, hum, press = [], float(humidity), float(pressure)
    for i in range(config.FORECAST_DAYS):
        hum = max(0.0, min(100.0, hum + rng.uniform(-config.HUMIDITY_STEP, config.HUMIDITY_STEP)))
        press += rng.uniform(-config.PRESSURE_STEP, config.PRESSURE_STEP)
        out.append(predict_day(start + timedelta(days=i), hum, press, tmodel, rmodel))
    if log:
        log.event(trace, "B7", 4, "week_forecast",
                  {"days": len(out), "min_avg_temp": round(min(d["avg_temp"] for d in out), 2),
                   "max_avg_temp": round(max(d["avg_temp"] for d in out), 2),
                   "rain_days": sum(d["rain"] for d in out)}, duration_ms=t())
    return out


def suggestion(avg_temp, is_raining, rng=random):
    """B7.5. One of three tips for the temperature band and rain. Bands: config.HOT_C, MILD_C."""
    if is_raining:
        if avg_temp >= config.HOT_C:
            tips = ["It's humid! Wear breathable fabrics.", "Carry an umbrella, dress light.", "Hydrate well!"]
        elif avg_temp >= config.MILD_C:
            tips = ["Perfect weather for filter coffee!", "Carry a light raincoat.", "Roads might be slippery."]
        else:
            tips = ["It's chilly and wet! Wear a jacket.", "Keep warm with hot soup.", "Avoid getting wet."]
    else:
        if avg_temp >= config.HOT_C:
            tips = ["Stay hydrated!", "Use sunscreen.", "Wear light clothing."]
        elif avg_temp >= config.MILD_C:
            tips = ["Perfect weather for a walk!", "Great day for outdoor dining.", "Open the windows."]
        else:
            tips = ["Wear a sweater.", "Lip balm is your friend.", "Good weather for a warm shower."]
    return rng.choice(tips)
