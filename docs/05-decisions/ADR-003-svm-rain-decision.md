# ADR-003 Rain is the SVC's class; the percentage is Platt-scaled probability

**Status:** Accepted (as-is; reconstructed while re-documenting, 2026-12-09)
**Blocks:** B6, B7

## Context
The dashboard shows "Likely (55 %)" or "Unlikely (69 %)". The word comes from `SVC.predict`; the number from `SVC.predict_proba` (`original/dashboard_app.py:84-85, 162-168`). In scikit-learn, `predict_proba` on an SVC is fitted separately (Platt scaling with internal cross-validation), so the two can disagree near the boundary: `predict` can say rain while the probability is under 50 %.

The SVM input also uses the raw day of year (1-366), where the LSTM uses sine and cosine.

## Options
| Option | For | Against |
|---|---|---|
| A. Class from `predict`, number from `predict_proba` (as-is) | No retraining | Rare "Likely (45 %)" contradictions |
| B. Class = `p_rain ≥ threshold` | Word and number always agree; threshold can be tuned for recall (SC2) | Changes behaviour; needs a threshold chosen on validation data |
| C. Drop the percentage, show only the class | No contradiction | Loses useful information |

## Decision
Keep A for now and log both values in `rain_predicted`, so the flow log shows how often they disagree. Move to B when the IMD validation split is available to choose the threshold.

## Consequences
- `RAIN_THRESHOLD = 0.5` in `config.py` is only drawn on the metrics graph today.
- Raw day of year makes 31 Dec and 1 Jan look 364 days apart to the SVM; sine/cosine (as in K4) is the fix if retraining.
