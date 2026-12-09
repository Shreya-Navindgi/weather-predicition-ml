# 02 Architecture

This page is the **one source of truth for block IDs**. Every other file (block docs, contracts, flows, the flow log, code comments) uses the IDs in the Blocks table below.

## Context

```mermaid
flowchart LR
  U([Resident / farmer]) -->|opens dashboard| SYS[Weather station + ML dashboard]
  M([Maintainer]) -->|model files, HF token| SYS
  API([Open-Meteo archive API]) -->|daily humidity, pressure| SYS
  PI([Raspberry Pi + DHT11 + BMP280]) -->|local readings, to-be| SYS
```

The system runs in three places: a **GitHub Actions** job (daily logger), a **Hugging Face** dataset and Space (storage and dashboard), and a **Raspberry Pi** (sensor node, and able to run the headless pipeline).

## As-is

What the code does today, in two scripts written by different team members.

| Order | What happens | Where |
|---|---|---|
| 1 | Every day at 06:00 IST, a GitHub Action runs the logger | `.github/workflows/daily_weather.yml` |
| 2 | Logger downloads `weather_data.csv` from the HF dataset (renames old column names) | `original/logger_main.py:62-91` |
| 3 | Logger fetches yesterday's humidity and surface pressure from **Open-Meteo**, not from the Pi sensors | `original/logger_main.py:19-50, 102-115` |
| 4 | Logger appends the day and uploads the whole CSV | `original/logger_main.py:117-132` |
| 5 | Dashboard loads 5 model files at start-up | `original/dashboard_app.py:17-39` |
| 6 | Dashboard reads the last 30 rows of the dataset | `original/dashboard_app.py:42-59` |
| 7 | `get_prediction`: date → sin/cos features → LSTM → (max, min) → SVM with avg temp → rain | `original/dashboard_app.py:62-93` |
| 8 | UI: today's numbers, a suggestion, the model run on the last 30 days, a 7-day random-walk forecast | `original/dashboard_app.py:117-246` |

The Pi + DHT11 + BMP280 setup (report Fig. 4.2) was built and tested, but its reading script is not in either repo, and no row in the dataset comes from it (FN12). Both report diagrams show the sensors feeding the models; in the deployed system Open-Meteo does.

## To-be

```mermaid
flowchart LR
  S1[(S1 Open-Meteo API)] -->|K1 daily rows| B2[B2 Daily logger]
  B1[B1 Sensor node] -->|K1 daily rows| B2
  B2 -->|K2 dataset CSV| S2[(S2 HF dataset)]
  S2 -->|K2 dataset CSV| B3[B3 History loader]
  B3 -->|K3 last 30 days| B7[B7 Dashboard]
  B7 -->|K8 day request| B4[B4 Feature builder]
  B4 -->|K4 LSTM row| B5[B5 LSTM temperature]
  B5 -->|K5 temperature| B4
  B4 -->|K6 SVM row| B6[B6 SVM rain]
  B6 -->|K7 rain result| B7
  S5[(S5 model files)] -->|K11 model files| B5
  S5 -->|K11 model files| B6
  B7 -->|K9 forecast CSV| S3[(S3 data/output)]
  B8[B8 Telemetry] -.->|K10 flow event| S4[(S4 flow log)]
```

B8 receives events from every block; those dotted edges are left out to keep the diagram readable. B8 also **reads** S4 to draw the live metrics (`src/metrics_app.py`). B5's temperature also goes to B7 for display, inside the same K5 shape.

What changed from the as-is: the dashboard logic is split out of the Streamlit script so it runs and is tested without a browser; every block logs to the flow log; the logger has a timeout and fails loudly. The models, features and screen are unchanged.

## Blocks

| ID | Block | Responsibility | As-is | To-be code |
|---|---|---|---|---|
| B1 | Sensor node | Raspberry Pi reads DHT11 (humidity, temperature) and BMP280 (pressure) and writes daily rows | Not in any repo (FN12) | `src/sensors.py` (to add) |
| B2 | Daily logger | Once a day, adds yesterday's row to the HF dataset | `original/logger_main.py` | `src/logger.py` |
| B3 | History loader | Reads the dataset, returns the last 30 days or a fallback | `original/dashboard_app.py:42-59` | `src/history.py` |
| B4 | Feature builder | Turns a date and readings into the two models' input rows | `original/dashboard_app.py:63-66, 81` | `src/features.py` |
| B5 | LSTM temperature | Predicts the day's max and min temperature | `original/dashboard_app.py:19-25, 67-78` | `src/temperature.py` |
| B6 | SVM rain | Classifies rain / no rain with a probability (Shreya) | `original/dashboard_app.py:27-29, 81-85` | `src/rain.py` |
| B7 | Dashboard | Loads models, asks for one day, the history curve and the week, shows or writes them | `original/dashboard_app.py:96-246` | `src/forecast.py`, `src/app.py`, `src/run_pipeline.py` |
| B8 | Telemetry | Writes every flow event; summarises them into performance metrics | none | `src/flowlog.py`, `src/metrics.py`, `src/metrics_app.py` |

## Stores

| ID | Store | Lifetime | Committed? |
|---|---|---|---|
| S1 | Open-Meteo archive API | External | No |
| S2 | HF dataset `pi-sensor-log/weather_data.csv` | Appended daily, kept for ever | A snapshot: `data/input/weather_data.csv` |
| S3 | `data/output/forecast_<date>.csv` | One file per headless run | One sample only |
| S4 | `logs/flow.jsonl` | Appended per run | No. A scrubbed `logs/flow.sample.jsonl` only |
| S5 | Model files: `saved_model.keras`, `scaler_X.pkl`, `scaler_y.pkl`, `svm_model.joblib`, `scaler.joblib` | Replaced on retraining | Yes, in `models/` (about 0.9 MB; no personal data) |
