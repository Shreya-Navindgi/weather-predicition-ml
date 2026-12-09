# data/

## Input

| File | What | Source | Rows |
|---|---|---|---|
| `input/weather_data.csv` | Daily mean humidity (%) and **surface** pressure (hPa) for Bangalore, written by B2 Daily logger | Snapshot of the Hugging Face dataset `Shivansh1969/pi-sensor-log`, taken 2026-12-09 | 159 days, 2025-11-26 to 2026-05-03 |
| `input/Bangalore_TEMP-prediction_final.csv` | IMD Pune daily temperature, humidity and pressure, 2000-2023: the **training** data for B5 and B6 | IMD Pune (see the project report, Phase 1) | *Not added yet* |

The logged series stops on 2026-05-03; B2 has not added a day since (finding FN11). No column holds
temperature or rain, so these rows can feed the models but cannot score them (FN5).

## Output

| File | What | Written by |
|---|---|---|
| `output/forecast_<date>.csv` | `kind,date,max_temp,min_temp,avg_temp,rain,p_rain` (contract K9): one `today` row, 30 `model_past` rows, 7 `forecast` rows | `src/run_pipeline.py` |
| `output/sample_forecast_2026-05-04.csv` | A committed copy of the real run in the sample log (seed 1) | copied by hand |

No personal data: every row is a date and a weather value.
