# B7 Dashboard

**Responsibility (one sentence):** load the models, then for the chosen date show (or write) the day's forecast, the model's curve for the last 30 days and a 7-day forecast.
**Not responsible for:** how a single prediction is made (B4-B6).

## Inputs
| Name | From | Shape / type | Example | Required? |
|---|---|---|---|---|
| History | B3 | K3 | 30 rows | No: empty gives fallback inputs |
| Rain result | B6 | K7 | `{"rain": 0, "p_rain": 0.31}` | Yes |
| Temperature | B5 | K5 | `{"avg_temp": 24.6, …}` | Yes |
| User inputs | Sidebar, or `--date --humidity --pressure` | date, float, float | `2026-05-04, 60, 911` | No: default to the last logged day + 1 |

## Outputs
| Name | To | Shape / type | Example |
|---|---|---|---|
| Day request | B4 | K8 | `(2026-05-04, 60.0, 911.0)` |
| Screen | User | Streamlit page | metrics, chart, 7-day table |
| Forecast file | S3 | K9 | `data/output/forecast_2026-05-04.csv` |

## Steps
1. Start-up: load B5 and B6 once (`st.cache_resource`); on failure show the error and stop (headless: exit 1).
2. One day: send K8 to B4 for the chosen date, humidity and pressure; get back max, min, average and rain.
3. History curve: run step 2 for each of the 30 history rows. This is the model's output, not measured temperature (FN5).
4. Week: from the chosen date, 7 days; each day humidity moves by up to ±2 % and pressure by up to ±1 hPa at random, then step 2 (FN2).
5. Suggestion: pick one of three tips for the temperature band (≥ 30, 20-30, < 20 °C) and rain.
6. Headless only: write today, the 30-day curve and the week to the K9 CSV.

## Config
| Key | Default | Why this value | Where it is set |
|---|---|---|---|
| `FORECAST_DAYS` | 7 | One week ahead, as in the report | `src/config.py` |
| `HUMIDITY_STEP`, `PRESSURE_STEP` | 2.0, 1.0 | As-is random-walk sizes; no source | `src/config.py` |
| `HOT_C`, `MILD_C` | 30, 20 | As-is suggestion bands; no source | `src/config.py` |
| `--seed` | none | Fixes the random walk so two runs match | `src/run_pipeline.py` |

## State
Models for the life of the process; nothing else between page loads.

## Errors
| Case | What happens now | What should happen | Log event |
|---|---|---|---|
| Models don't load | Error message; page stops; headless exit 1 | Same | `model_load_failed` (B5/B6) |
| Any exception while forecasting | Error message on the page | Same, and logged (as-is: not logged) | `forecast_failed` |
| Same inputs, page reloaded | Different 7-day forecast and suggestion (FN2) | Seeded, or real forecasts for future inputs | `week_forecast` |

## Log events
| event | when | fields |
|---|---|---|
| `app_started` | step 1 | `counts.seed` (headless) |
| `day_forecast` | step 2 | `counts.date`, `counts.avg_temp`, `counts.p_rain` |
| `forecast_failed` | step 2 | error text |
| `history_curve` | step 3 | `counts.days` |
| `week_forecast` | step 4 | `counts.days`, `counts.min_avg_temp`, `counts.max_avg_temp`, `counts.rain_days` |
| `output_written` | step 6 | `counts.rows` |

## Code
As-is: `original/dashboard_app.py:96-246`. To-be: `src/forecast.py` (logic), `src/app.py` (Streamlit), `src/run_pipeline.py` (headless).

## Open questions
- The as-is "Generate Forecast" button does nothing (FN10). Dropped in the to-be; is a button wanted for the Pi's touchscreen?
- The report's screenshots show max/avg/min lines and a rain-probability column that the current code does not draw (FN13).
