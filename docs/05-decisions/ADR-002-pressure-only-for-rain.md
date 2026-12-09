# ADR-002 Use pressure for rain, not for temperature

**Status:** Accepted (as-is; decision recorded in the project report, ch. 5)
**Blocks:** B4, B5, B6

## Context
The exploratory analysis on the IMD data (report, Table 5.1) found pressure correlates about 0.05 with temperature, and that its min, max and average columns are almost identical (0.99-1.00) because Bangalore's pressure barely moves. Temperature and humidity correlate about −0.53.

## Options
| Option | For | Against |
|---|---|---|
| A. Pressure in both models | One feature set | Adds noise to the LSTM for no signal |
| B. Pressure only in the SVM (as-is) | Follows the correlation analysis; pressure drops are the classic rain signal | The SVM's pressure must be on the same scale as in training (FN3) |
| C. Pressure in neither | Simplest | Throws away the one feature known to precede rain |

## Decision
B. The LSTM row (K4) is `[day_sin, day_cos, humidity]`; the SVM row (K6) adds pressure.

## Consequences
- A correlation near zero with **temperature** says nothing about **rain**; whether pressure helps the SVM was not measured. A feature-importance or with/without test belongs with SC2.
- Pressure units are now part of contract K1 (surface hPa).
