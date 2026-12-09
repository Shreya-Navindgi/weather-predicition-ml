"""B5 LSTM temperature model: predict the day's max and min temperature.

As-is: original/dashboard_app.py lines 19-25 (loading) and 67-76 (predicting).
"""
import os

import joblib

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")   # hide TensorFlow start-up chatter; errors still show

import config


class ModelLoadError(Exception):
    pass


class TemperatureModel:
    def __init__(self, model, scaler_x, scaler_y):
        self.model, self.scaler_x, self.scaler_y = model, scaler_x, scaler_y

    @classmethod
    def load(cls, model_dir=None, log=None, trace=None):
        """B5.1 load the Keras model and its two scalers."""
        model_dir = model_dir or config.MODEL_DIR
        t = log.timer() if log else None
        try:
            from tensorflow.keras.models import load_model   # imported here: TF takes ~5 s to import
            m = cls(load_model(model_dir / config.LSTM_MODEL),
                    joblib.load(model_dir / config.LSTM_SCALER_X),
                    joblib.load(model_dir / config.LSTM_SCALER_Y))
        except Exception as e:
            if log:
                log.event(trace, "B5", 1, "model_load_failed", {"files": 3}, duration_ms=t(),
                          error=f"{type(e).__name__}: {e}")
            raise ModelLoadError(str(e)) from e
        if log:
            log.event(trace, "B5", 1, "model_loaded", {"files": 3}, duration_ms=t())
        return m

    def predict(self, row, log=None, trace=None):
        """B5.2-B5.3. row: K4, shape (1, 3). Returns K5 {max_temp, min_temp, avg_temp}."""
        t = log.timer() if log else None
        x = self.scaler_x.transform(row)
        # One time step of 3 features: the model sees a single day, not a sequence,
        # so the "memory" in LSTM is never used (FN1, ADR-001).
        x = x.reshape((1, 1, 3))
        y = self.scaler_y.inverse_transform(self.model.predict(x, verbose=0))
        # Output column order (max, min) is how the original code reads it; the training
        # script that fixes this order is not in the repo (FN8).
        max_t, min_t = float(y[0, 0]), float(y[0, 1])
        # avg = midpoint of max and min, not a model output (FN7).
        out = {"max_temp": max_t, "min_temp": min_t, "avg_temp": (max_t + min_t) / 2}
        if log:
            log.event(trace, "B5", 3, "temp_predicted",
                      {k: round(v, 2) for k, v in out.items()}, duration_ms=t())
        return out
