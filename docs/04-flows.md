# 04 Flows

Each flow is a path through the blocks. A step is written `B<n>.<step>`, using the step numbers in that block's doc. The **Proves it with** event is the log line that shows the flow happened. Filter [logs/flow.sample.jsonl](../logs/flow.sample.jsonl) by run and trace to see it. [06-run-and-test.md](06-run-and-test.md) has the command that reproduces each flow.

Trace prefixes: `s-` start-up, `p-` one forecast (a page load or a headless run), `d-` one daily logger job.

| ID | Flow | Steps | Proves it with | Trace in the sample log |
|---|---|---|---|---|
| F1 | Forecast for the day after the last logged day (main flow) | B3.2 → B4.2 → B5.3 → B4.3 → B6.3 → B7.2 → B7.3 → B7.4 → B7.6 → B8.2 | `week_forecast` | `p-000002` (first run) |
| F2 | Start-up: both models load | B7.1 → B5.1 → B6.1 | `model_loaded` | `s-000001` (first run) |
| F3 | History can't be read: fallback inputs, forecast still made | B3.3 → B4.2 → B5.3 → B6.3 → B7.2 | `history_unavailable` | `p-000002` (second run) |
| F4 | Start-up failure: model files missing | B7.1 → B5.1 → B8.2 | `model_load_failed` | `s-000001` (third run) |
| F5 | Daily logger without a token | B2.1 | `hf_token_missing` | `d-000001` |

F1 is the main flow; F3, F4 and F5 are error flows. The daily logger's success path (B2.2 → B2.3 → B2.4, `uploaded`) is not in the sample: the build machine can't reach Hugging Face or Open-Meteo (see 06).

## F1: a forecast

```mermaid
sequenceDiagram
  participant B3 as B3 History
  participant B7 as B7 Dashboard
  participant B4 as B4 Features
  participant B5 as B5 LSTM
  participant B6 as B6 SVM
  participant B8 as B8 Telemetry
  B3->>B7: K3 30 rows (history_loaded)
  B7->>B4: K8 next day, last humidity, last pressure
  B4->>B5: K4 [sin, cos, humidity] (features_built)
  B5->>B4: K5 max, min, avg (temp_predicted)
  B4->>B6: K6 [doy, avg, humidity, pressure] (features_built)
  B6->>B7: K7 rain, p_rain (rain_predicted)
  B7->>B7: one day (day_forecast)
  B7->>B7: 30 past days through the models (history_curve)
  B7->>B7: 7 days, random-walk inputs (week_forecast)
  B7->>B7: K9 CSV (output_written)
  B8->>B8: totals (run_ended)
```

## F3: history unavailable

```mermaid
sequenceDiagram
  participant B3 as B3 History
  participant B7 as B7 Dashboard
  participant B4 as B4 Features
  participant B5 as B5 LSTM
  participant B6 as B6 SVM
  B3->>B3: file missing (history_unavailable)
  B3->>B7: empty K3
  B7->>B4: K8 today + 1, 70 %, 1009 hPa (fallbacks)
  B4->>B5: K4 (features_built)
  B5->>B4: K5 (temp_predicted)
  B4->>B6: K6 (features_built)
  B6->>B7: K7 (rain_predicted)
  B7->>B7: day_forecast
  Note over B7: 1009 hPa is sea-level pressure; logged values are ~913 (FN3)
```

## F4: model files missing

```mermaid
sequenceDiagram
  participant Op as Operator
  participant B7 as B7 Dashboard
  participant B5 as B5 LSTM
  participant B8 as B8 Telemetry
  Op->>B7: run_pipeline.py --models data/input/no-models
  B7->>B7: app_started
  B7->>B5: load
  B5->>B5: saved_model.keras not found (model_load_failed)
  B5-->>B7: ModelLoadError
  B7->>B8: run_ended, exit 1
  B7-->>Op: message, exit status 1
  Note over B7: As-is dashboard: st.stop(), no exit status, no log
```

## F5: daily logger without a token

```mermaid
sequenceDiagram
  participant GA as GitHub Actions
  participant B2 as B2 Logger
  GA->>B2: python src/logger.py
  B2->>B2: HF_TOKEN not set (hf_token_missing)
  B2-->>GA: exit status 1, job shows red
  Note over B2: Same exit status as the as-is; the other failures used to exit 0 (FN6)
```
