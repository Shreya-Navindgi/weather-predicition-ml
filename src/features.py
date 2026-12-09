"""B4 Feature builder: turn a date and the day's readings into model inputs.

As-is: original/dashboard_app.py lines 63-66 and 80 (inside get_prediction).
"""
import datetime

import numpy as np

import config


def day_of_year(date_obj):
    return date_obj.timetuple().tm_yday


def season_features(date_obj):
    """B4.1. Day of year as a point on a circle, so 31 Dec and 1 Jan are close.
    A raw day number would tell the model they are 364 days apart."""
    doy = day_of_year(date_obj)
    angle = 2 * np.pi * doy / config.DAYS_PER_YEAR
    return doy, float(np.sin(angle)), float(np.cos(angle))


def lstm_row(date_obj, humidity):
    """B4.2, contract K4: [day_sin, day_cos, humidity], unscaled. Pressure is left out on
    purpose: the report found it correlates about 0.05 with temperature (ADR-002)."""
    if not isinstance(date_obj, datetime.date):
        raise TypeError("date_obj must be a datetime.date")
    if humidity is None or not (0 <= float(humidity) <= 100):
        raise ValueError(f"humidity must be 0-100, got {humidity}")
    _, s, c = season_features(date_obj)
    return np.array([[s, c, float(humidity)]])


def svm_row(date_obj, avg_temp, humidity, pressure):
    """B4.3, contract K6: [day_of_year, avg_temp, humidity, pressure], unscaled.
    The column order must match how the SVM scaler was fitted; the training script
    that fixes it is not in any repo yet (FN8)."""
    if pressure is None or not (800 <= float(pressure) <= 1100):
        raise ValueError(f"pressure must be 800-1100 hPa, got {pressure}")
    return np.array([[day_of_year(date_obj), float(avg_temp), float(humidity), float(pressure)]])
