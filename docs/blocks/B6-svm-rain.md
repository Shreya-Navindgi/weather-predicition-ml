# B6 SVM rain

**Responsibility (one sentence):** say whether it will rain on a day, and with what probability, from the season, the predicted temperature, humidity and pressure.
**Not responsible for:** how much rain, or the 7-day loop (B7).

**My part of the project (Shreya):** this model: choosing the features, training the RBF-kernel SVC with probability estimates, and fitting its scaler.

## Inputs
| Name | From | Shape / type | Example | Required? |
|---|---|---|---|---|
| SVM row | B4 | K6 | `[[124, 24.6, 60.0, 911.0]]` | Yes |
| Model files | S5 | K11 | `svm_model.joblib`, `scaler.joblib` | Yes |

## Outputs
| Name | To | Shape / type | Example |
|---|---|---|---|
| Rain result | B7 | K7 | `{"rain": 0, "p_rain": 0.31}` |

## Steps
1. Load the SVC and its `StandardScaler` once, at start-up. Refuse a model trained without `probability=True`, because step 3 needs `predict_proba`.
2. Scale the row. SVMs measure distances, so without scaling pressure (~913) would drown out humidity (0-100) and the day number.
3. `predict` gives the class; `predict_proba[:, 1]` gives the probability of rain.

## Config
| Key | Default | Why this value | Where it is set |
|---|---|---|---|
| Kernel | RBF | Rain vs no-rain is not separable by a straight line in these 4 features (report, ch. 4) | the model file |
| `RAIN_THRESHOLD` | 0.5 | Only used to draw the line on the metrics graph; the class comes from `predict` ([ADR-003](../05-decisions/ADR-003-svm-rain-decision.md)) | `src/config.py` |

## State
The loaded model and scaler, for the life of the process.

## Errors
| Case | What happens now | What should happen | Log event |
|---|---|---|---|
| A model file missing | `ModelLoadError`; dashboard stops; headless run exits 1 | Same | `model_load_failed` |
| SVC without `probability=True` | `ModelLoadError` at start-up (as-is: crash on the first forecast) | Same | `model_load_failed` |
| `predict` = 1 but `p_rain` < 0.5 | Shows "Likely (45 %)" | Decide on one rule (ADR-003, FN4) | `rain_predicted` |
| Pressure on a different scale from training | Undetectable here (FN3) | Check against the IMD training data | `rain_predicted` |

## Log events
| event | when | fields |
|---|---|---|
| `model_loaded` | step 1 | `counts.files` = 2 |
| `model_load_failed` | step 1 | `counts.files`, error text |
| `rain_predicted` | step 3 | `counts.rain`, `counts.p_rain` |

## Code
As-is: `original/dashboard_app.py:27-29` (load) and `:81-85` (predict). To-be: `src/rain.py`.

## Open questions
- **Answered:** the training pressure averaged 988.7 hPa (std 30.8), not the ~913 hPa the logger supplies, so every live input is ~2.5 std below the mean (FN3). Fix the units before trusting live rain predictions.
- Accuracy, precision and recall on a held-out year aren't recorded anywhere (SC2). The model keeps 85 % of its training days as support vectors (FN15), which suggests weak separation.
- Trained with scikit-learn 1.7.1 on 6,505 days; RBF kernel, C = 1.0, gamma = "scale", `probability=True` (read from the model file).
