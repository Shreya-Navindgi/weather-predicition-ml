# 03 Contracts

One row per arrow in the [block view](02-architecture.md#to-be). An arrow's label starts with its contract ID. Examples are real values from `data/input/weather_data.csv` or made up; none is about a person.

| ID | From → To | Shape | Example | Owner | Test |
|---|---|---|---|---|---|
| K1 | S1, B1 → B2 | One row per day: `Date_Time` (YYYY-MM-DD, IST day), `Humidity_Percent` (daily mean, %), `Pressure_hPa` (daily mean **surface** pressure, hPa) | `2026-05-03,60,911.0` | B2 | `tests/test_contracts.py::test_k1_k2_logged_csv_columns` |
| K2 | B2, S2 → S2, B3 | CSV file with header `Date_Time,Humidity_Percent,Pressure_hPa`, one K1 row per day, appended in date order | `data/input/weather_data.csv` (159 rows) | B2 | `tests/test_contracts.py::test_k1_k2_logged_csv_columns` |
| K3 | B3 → B7 | DataFrame: the K2 columns plus `Date` (`datetime.date`), sorted by `Date`, at most 30 rows; or empty | 30 rows, 2026-04-04 … 2026-05-03 | B3 | `tests/test_contracts.py::test_k3_history_is_last_30_sorted` |
| K4 | B4 → B5 | `float[1][3]` = `[day_sin, day_cos, humidity]`, unscaled; sin² + cos² = 1 | `[[0.857, -0.515, 60.0]]` for 4 May | B4 | `tests/test_contracts.py::test_k4_lstm_row_shape` |
| K5 | B5 → B4, B7 | `{max_temp, min_temp, avg_temp}` in °C; `avg_temp` = (max + min) / 2 | `{"max_temp": 35.51, "min_temp": 23.07, "avg_temp": 29.29}` (4 May, real run) | B5 | `tests/test_contracts.py::test_k5_temperature_keys_and_order` |
| K6 | B4 → B6 | `float[1][4]` = `[day_of_year, avg_temp, humidity, pressure]`, unscaled, in this order | `[[124, 29.29, 60.0, 911.0]]` | B4 | `tests/test_contracts.py::test_k6_svm_row_order` |
| K7 | B6 → B7 | `{rain: 0 or 1, p_rain: 0.0-1.0}`; `p_rain` is `predict_proba[:, 1]` | `{"rain": 0, "p_rain": 0.149}` (4 May, real run) | B6 | `tests/test_contracts.py::test_k7_rain_output` |
| K8 | B7 → B4 | `(date: datetime.date, humidity: 0-100 %, pressure: 800-1100 hPa)`; out-of-range raises | `(date(2026, 5, 4), 60.0, 911.0)` | B7 | `tests/test_contracts.py::test_k8_day_request_ranges` |
| K9 | B7 → S3 | CSV `kind,date,max_temp,min_temp,avg_temp,rain,p_rain`; `kind` ∈ `today`, `model_past`, `forecast`; 1 + ≤ 30 + 7 rows | `forecast,2026-05-05,35.55,23.09,29.32,0,0.148` ([sample](../data/output/sample_forecast_2026-05-04.csv)) | B7 | `tests/test_contracts.py::test_k9_output_csv` |
| K10 | B8 → S4 | One JSON line per event: `ts, app, run, trace, block, step, event, counts, duration_ms, error`; `counts` holds numbers and IDs only | see [logs/flow.sample.jsonl](../logs/flow.sample.jsonl) | B8 | `tests/test_contracts.py::test_k10_flow_line_fields` |
| K11 | S5 → B5, B6 | Five files in `models/`: `saved_model.keras` (Keras 3), `scaler_X.pkl`, `scaler_y.pkl`, `svm_model.joblib` (SVC, `probability=True`), `scaler.joblib` | the files in the HF Space | Maintainer | `tests/test_contracts.py::test_k11_model_file_names` |

## Notes from the audit

- **K1, K2:** pressure is **surface** pressure from Open-Meteo (about 913 hPa here). The dashboard's fallback (1009 hPa) and the report's test input (900 hPa, "low pressure") look like sea-level thinking. The SVM's scaler shows it was trained on pressure averaging 988.7 hPa, so live inputs are off-scale (finding FN3, confirmed). The contract says "surface" because that is what is logged; B6 needs a conversion or retraining.
- **K1:** the column names changed on 27 Dec 2025 (`Date` → `Date_Time`, and so on). B2 renames the old ones; B3 rejects them.
- **K3:** "30 rows" is not "30 days": a gap in logging makes the window longer.
- **K5, K6:** the SVM's temperature input is B5's **predicted** average, not a measured one, so an LSTM error passes straight into the rain decision.
- **K6:** the order is confirmed by the names saved in the SVM's scaler: `day_of_year, tavg, humidity_average, pressure_average`; `src/rain.py` passes them by name. The day of year goes in raw (1-366), unlike K4's sine/cosine. Recorded in [ADR-003](05-decisions/ADR-003-svm-rain-decision.md).
- **K7:** the as-is shows `p_rain` when the class is 1 and `1 − p_rain` otherwise; `rain` comes from `predict`, which can disagree with `p_rain > 0.5` (FN4).
- **K11:** saved with scikit-learn 1.7.1 (pinned in `requirements.txt`); the LSTM's `scaler_y` ranges (22-39 °C, 12-25 °C) confirm the output order is (max, min).
