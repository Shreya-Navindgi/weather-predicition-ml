# 01 Problem

## Users

| Actor | What they do with it |
|---|---|
| Resident or commuter in Bangalore | Opens the dashboard to see tomorrow's temperature and whether to carry an umbrella |
| Small farmer or field planner (the report's target user) | Checks the 7-day trend before irrigating or harvesting |
| Maintainer (our team) | Keeps the daily logger running, retrains and replaces the model files |
| Reviewer / mentor | Runs the pipeline headless and reads the flow log and metrics |

## Need

National forecasts are made for large areas and are not tied to one place, and a professional weather station is too expensive for a household or a small farm. The project report asks for a low-cost station that logs local readings and also **predicts**: the day's temperature range and whether it will rain, from humidity and pressure that a Raspberry Pi with two cheap sensors can measure.

## Rules

1. **Inputs for a day** are that day's mean relative humidity (%) and mean surface pressure (hPa), plus the date.
2. **Temperature** for a day is the LSTM's (max, min) pair; the **average** shown is their midpoint, not a separate prediction.
3. **Rain** for a day is the SVM's class (1 = rain). The percentage shown is the SVM's probability for the class it chose.
4. **History** is the last 30 logged days. The history line on the chart is the model run on those days, because no measured temperature is logged (finding FN5).
5. **Forecast** is 7 days from the chosen date. With no future readings, humidity and pressure take a small random step each day (FN2).
6. If history can't be read, the dashboard still opens with fallback inputs (70 %, 1009 hPa) and says so.

## Success criteria

Targets, not measured yet. SC1 and SC2 need the IMD test split or a month of logged temperature and rain, which the logger does not collect today (FN5).

| # | Criterion | Target | How to measure |
|---|---|---|---|
| SC1 | Temperature error | Mean absolute error ≤ 2 °C on max and min, on a held-out year of IMD data | Score the LSTM on 2023 after training on 2000-2022 |
| SC2 | Rain detection | Recall ≥ 70 % and precision ≥ 60 % for rain days on the same held-out year | Confusion matrix of the SVM on 2023 |
| SC3 | Page speed | A forecast (today + 30-day curve + 7 days) in ≤ 3 s on a Raspberry Pi 3B+ after start-up. Measured on a cloud CPU: about 2 s (06, benchmark); not yet on the Pi | `run_ended.duration_ms` minus start-up, and `week_forecast.duration_ms`, in the flow log |
| SC4 | Logger reliability | ≥ 95 % of days logged in a 30-day window | Count dates in `weather_data.csv`; `fetch_failed` / `upload_failed` events |

## Non-goals

- Hour-by-hour forecasts, rain amount (mm), or warnings for cyclones and floods.
- Any place other than Bangalore: the models were trained on one IMD grid cell.
- Replacing IMD forecasts. This is a teaching-scale, single-station system.
- Air-quality prediction, though the report mentions sensing it.
