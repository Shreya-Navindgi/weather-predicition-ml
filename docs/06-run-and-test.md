# 06 Run and test

## Setup (once)

```bash
git clone https://github.com/Shreya-Navindgi/weather-predicition-ml.git
cd weather-predicition-ml
python3 -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

The five model files go in `models/` (contract K11). They are in the Hugging Face Space `Shivansh1969/Combined-Weather-Dashboard` → Files.

## Run

| What | Command | Needs |
|---|---|---|
| Tests | `python -m pytest tests` | nothing else: stand-in models |
| Headless forecast (writes `data/output/` and `logs/flow.jsonl`) | `python src/run_pipeline.py --seed 1` | `models/` |
| Weather dashboard | `streamlit run src/app.py` | `models/` |
| Live performance metrics, next to the dashboard | `streamlit run src/metrics_app.py --server.port 8502` | a `logs/flow.jsonl` |
| Metrics once, as a PNG | `python src/metrics.py` → `docs/img/metrics.png` | a `logs/flow.jsonl` |
| Live history instead of the snapshot | `WEATHER_HISTORY=hf://datasets/Shivansh1969/pi-sensor-log/weather_data.csv streamlit run src/app.py` | internet |
| Daily logger by hand | `HF_TOKEN=... python src/logger.py` | a token with write access to the dataset |

## Reproduce each flow in the sample log

| Flow | Command |
|---|---|
| F1 main forecast, F2 start-up | `python src/run_pipeline.py --seed 1` |
| F3 history unavailable | `python src/run_pipeline.py --seed 1 --history data/input/missing.csv` |
| F4 model files missing | `python src/run_pipeline.py --models data/input/no-models` (exit status 1) |
| F5 logger with no token | `env -u HF_TOKEN python src/logger.py` (exit status 1) |

## Tests

18 tests in `tests/`: one per contract (K1-K11) in `test_contracts.py`, and empty and broken inputs in `test_inputs.py` (empty history CSV, old column names, missing model files, out-of-range humidity, logger with no token, Open-Meteo timeout). They use `tests/fakes.py` stand-in models, so the numbers in them mean nothing; they check shapes, order and error handling.

## Performance benchmark

One headless run per logged day for 2026-04-19 … 2026-05-03, each with that day's humidity and pressure:

```bash
tail -15 data/input/weather_data.csv | while IFS=, read d h p; do
  python src/run_pipeline.py --seed 1 --date $d --humidity $h --pressure $p --log logs/benchmark.jsonl --out /tmp/bench
done
python src/metrics.py logs/benchmark.jsonl          # table + docs/img/metrics.png
```

| Step | Median | p95 |
|---|---|---|
| B5 load LSTM + scalers (start-up, mostly importing TensorFlow) | 2,086 ms | 2,548 ms |
| B6 load SVM + scaler | 37 ms | 56 ms |
| B5 one temperature prediction | 176 ms | 209 ms |
| B6 one rain prediction | 2.3 ms | 3.0 ms |
| B7 30-day history curve (30 separate predictions, FN16) | 1,422 ms | 1,727 ms |
| B7 7-day forecast | 364 ms | 447 ms |
| Whole run | 4.08 s | 4.91 s |

15 runs, 195 events, 0 errors. A forecast after start-up takes about 2 s on this machine; SC3 (≤ 3 s on a Pi 3B+) still needs a run on the Pi.

![metrics](img/metrics.png)

## What was run, and what wasn't

- **Run here (2026-12-09, Python 3.13, Linux, cloud CPU, real model files):** all tests; F1-F5, saved as `logs/flow.sample.jsonl`; a 15-run benchmark (below).
- **Dashboard UI:** not opened in a browser here; it calls the same `forecast.py` functions as the headless run.
- **Not runnable here:** the daily logger against the real APIs (the build machine has no access to Open-Meteo or Hugging Face). The as-is logger last succeeded on 2026-05-03 (FN11).
- **Not runnable at all yet:** B1, because the sensor script is in no repo (FN12).
