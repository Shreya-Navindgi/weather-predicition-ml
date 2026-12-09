# B4 Feature builder

**Responsibility (one sentence):** turn a date and that day's readings into the exact input rows the LSTM and the SVM were trained on.
**Not responsible for:** scaling: each model block applies its own fitted scaler.

## Inputs
| Name | From | Shape / type | Example | Required? |
|---|---|---|---|---|
| Day request | B7 | K8 | `(2026-05-04, 60.0, 911.0)` | Yes |
| Temperature | B5 | K5 | `{"avg_temp": 24.6, …}` | For the SVM row only |

## Outputs
| Name | To | Shape / type | Example |
|---|---|---|---|
| LSTM row | B5 | K4 | `[[0.86, -0.51, 60.0]]` |
| SVM row | B6 | K6 | `[[124, 24.6, 60.0, 911.0]]` |

## Steps
1. Day of year (1-366), and its sine and cosine on a 365.25-day circle, so 31 December and 1 January are neighbours.
2. LSTM row: `[day_sin, day_cos, humidity]`. Reject humidity outside 0-100 and anything that isn't a date.
3. SVM row: `[day_of_year, avg_temp, humidity, pressure]`, using B5's average. Reject pressure outside 800-1100 hPa.

## Config
| Key | Default | Why this value | Where it is set |
|---|---|---|---|
| `DAYS_PER_YEAR` | 365.25 | Average year length including leap years | `src/config.py` |

## State
None.

## Errors
| Case | What happens now | What should happen | Log event |
|---|---|---|---|
| Humidity outside 0-100 | `ValueError` (as-is: passed to the model) | Same; the UI slider can't produce it | none: the exception reaches B7's `forecast_failed` |
| Pressure in kPa or bar | `ValueError` (as-is: passed to the model silently) | Same | none: as above |
| Feature order differs from training | Undetectable here: the training scripts are missing (FN8) | A test against the training notebook | none |

## Log events
| event | when | fields |
|---|---|---|
| `features_built` | steps 2 and 3 | `counts.doy`, and `counts.humidity` (step 2) or `counts.pressure` (step 3) |

## Code
As-is: `original/dashboard_app.py:63-66` (season) and `:81` (SVM row), inside `get_prediction`. To-be: `src/features.py`.

## Open questions
- The SVM gets the raw day number **and** no sine/cosine, so to it day 365 and day 1 are far apart. Was that intended (ADR-003)?
