"""Stand-in models with the same interface as the real ones, so tests run without the
model files. They are NOT the trained models: numbers from them mean nothing."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from rain import RainModel            # noqa: E402
from temperature import TemperatureModel  # noqa: E402


class Identity:
    def transform(self, x):
        return np.asarray(x, dtype=float)

    def inverse_transform(self, x):
        return np.asarray(x, dtype=float)


class FakeLSTM:
    def predict(self, x, verbose=0):
        assert x.shape == (1, 1, 3), x.shape          # what the real model needs (K4 after B5.2)
        hum = x[0, 0, 2]
        return np.array([[32 - hum / 20, 20 - hum / 40]])   # (max, min)


class FakeSVC:
    def predict(self, x):
        return np.array([int(self.predict_proba(x)[0][1] > 0.5)])

    def predict_proba(self, x):
        assert x.shape == (1, 4), x.shape
        p = min(1.0, max(0.0, x[0, 2] / 100))          # wetter air, more rain
        return np.array([[1 - p, p]])


def models():
    return TemperatureModel(FakeLSTM(), Identity(), Identity()), RainModel(FakeSVC(), Identity())
