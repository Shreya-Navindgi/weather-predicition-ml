# ADR-001 Feed the LSTM one day at a time

**Status:** Accepted (as-is; reconstructed while re-documenting, 2026-12-09)
**Blocks:** B4, B5

## Context
An LSTM's strength is reading a **sequence**: the last N days, so it can see a trend. The model in the Space takes input of shape (1, 1, 3): one sample, **one** time step, three features (`original/dashboard_app.py:71`). So each prediction sees only that day's season (sine, cosine) and humidity. The report describes the LSTM as remembering "seasonal trends from months ago", which a one-step input can't do; the season comes from the sine/cosine features instead.

The likely reason: the dashboard has to predict a day it has no history for (any date the user picks, and 7 days ahead), and a one-step model needs only that day's inputs.

## Options
| Option | For | Against |
|---|---|---|
| A. One step (as-is) | Works for any date with only humidity; simple; fast | It is a small dense network in LSTM clothing; no trend, no "yesterday was hot" |
| B. 7-day window of past readings | Uses the logged history; what an LSTM is for | Needs 7 real past days; the 7-day forecast would feed its own predictions back in |
| C. Replace with a plain regression on the same features | Honest about what it does; easier to explain | Retraining; the report and paper say LSTM |

## Decision
Keep A for this dossier: the task is to document, not retrain. Name it plainly in B5's doc and in the findings (FN1), so nobody claims trend-learning it doesn't do.

## Consequences
- The temperature for a day depends only on the date and humidity. Pressure doesn't enter it (see [ADR-002](ADR-002-pressure-only-for-rain.md)).
- If SC1 fails, try B before tuning A.
