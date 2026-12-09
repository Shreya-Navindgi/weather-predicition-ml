"""B6 SVM rain classifier: will it rain on this day, and how sure is the model.

My part of the project (Shreya). As-is: original/dashboard_app.py lines 27-29 (loading)
and 79-84 (predicting).
"""
import joblib
import pandas as pd

import config
from temperature import ModelLoadError


class RainModel:
    def __init__(self, model, scaler):
        self.model, self.scaler = model, scaler

    @classmethod
    def load(cls, model_dir=None, log=None, trace=None):
        """B6.1 load the SVC and its StandardScaler."""
        model_dir = model_dir or config.MODEL_DIR
        t = log.timer() if log else None
        try:
            m = cls(joblib.load(model_dir / config.SVM_MODEL), joblib.load(model_dir / config.SVM_SCALER))
            # predict_proba only exists when the SVC was trained with probability=True.
            # Check now, not on the first forecast (B6 Errors).
            if not hasattr(m.model, "predict_proba"):
                raise ModelLoadError("SVC was trained without probability=True")
        except Exception as e:
            if log:
                log.event(trace, "B6", 1, "model_load_failed", {"files": 2}, duration_ms=t(),
                          error=f"{type(e).__name__}: {e}")
            raise ModelLoadError(str(e)) from e
        if log:
            log.event(trace, "B6", 1, "model_loaded", {"files": 2}, duration_ms=t())
        return m

    def predict(self, row, log=None, trace=None):
        """B6.2-B6.3. row: K6, shape (1, 4). Returns K7 {rain, p_rain}."""
        t = log.timer() if log else None
        # The scaler was fitted on a DataFrame with columns day_of_year, tavg,
        # humidity_average, pressure_average (the K6 order); pass the same names so
        # scikit-learn can check the order instead of warning on every call.
        names = getattr(self.scaler, "feature_names_in_", None)
        if names is not None:
            row = pd.DataFrame(row, columns=names)
        x = self.scaler.transform(row)        # SVMs are distance-based: unscaled pressure (~913)
                                              # would swamp humidity (0-100)
        rain = int(self.model.predict(x)[0])
        # predict_proba comes from Platt scaling, fitted separately from the decision
        # boundary, so predict() and p_rain > 0.5 can disagree near 50 % (FN4).
        p_rain = float(self.model.predict_proba(x)[0][1])
        out = {"rain": rain, "p_rain": p_rain}
        if log:
            log.event(trace, "B6", 3, "rain_predicted", {"rain": rain, "p_rain": round(p_rain, 3)},
                      duration_ms=t())
        return out
