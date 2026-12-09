# B5 LSTM temperature

**Responsibility (one sentence):** predict the day's maximum and minimum temperature from the season and the day's humidity.
**Not responsible for:** rain (B6), or choosing which days to predict (B7).

## Inputs
| Name | From | Shape / type | Example | Required? |
|---|---|---|---|---|
| LSTM row | B4 | K4 | `[[0.86, -0.51, 60.0]]` | Yes |
| Model files | S5 | K11 | `saved_model.keras`, `scaler_X.pkl`, `scaler_y.pkl` | Yes |

## Outputs
| Name | To | Shape / type | Example |
|---|---|---|---|
| Temperature | B4, B7 | K5 | `{"max_temp": 29.8, "min_temp": 19.4, "avg_temp": 24.6}` |

## Steps
1. Load the Keras model and its two scalers once, at start-up.
2. Scale the row with `scaler_X` and reshape it to (1 sample, 1 time step, 3 features).
3. Predict, un-scale with `scaler_y`, read column 0 as max and column 1 as min, and take their midpoint as the average.

## Config
| Key | Default | Why this value | Where it is set |
|---|---|---|---|
| `LSTM_MODEL` etc. | `saved_model.keras`, `scaler_X.pkl`, `scaler_y.pkl` | The names in the HF Space | `src/config.py` |
| time steps | 1 | Fixed by how the model was trained; see [ADR-001](../05-decisions/ADR-001-one-step-lstm.md) | the model file |

## State
The loaded model and scalers, for the life of the process (`st.cache_resource` in the dashboard).

## Errors
| Case | What happens now | What should happen | Log event |
|---|---|---|---|
| A model file missing or unreadable | `ModelLoadError`; dashboard shows an error and stops; headless run exits 1 | Same (as-is: dashboard stopped; no exit status) | `model_load_failed` |
| Keras version can't read the file | Same as above | Pin the Keras version it was saved with | `model_load_failed` |

## Log events
| event | when | fields |
|---|---|---|
| `model_loaded` | step 1 | `counts.files` = 3 |
| `model_load_failed` | step 1 | `counts.files`, error text |
| `temp_predicted` | step 3 | `counts.max_temp`, `counts.min_temp`, `counts.avg_temp` |

## Code
As-is: `original/dashboard_app.py:19-25` (load) and `:67-78` (predict). To-be: `src/temperature.py`.

## Open questions
- Training code and the IMD CSV are not in any repo (FN8). The (max, min) order in step 3 is confirmed by `scaler_y`: column 0 spans 22-39 °C, column 1 spans 12-25 °C. Architecture from the file: LSTM(100) → Dense(50) → Dense(2), trained on 8,664 days.
- The report says the LSTM learns "long-term trends", but with one time step it sees one day at a time (FN1).
