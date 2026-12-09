# B3 History loader

**Responsibility (one sentence):** read the logged dataset and return the last 30 days sorted by date, or an empty frame and fallback inputs if it can't.
**Not responsible for:** fixing bad rows, or fetching new data (B2).

## Inputs
| Name | From | Shape / type | Example | Required? |
|---|---|---|---|---|
| Dataset | S2 (or the local snapshot) | K2 | `data/input/weather_data.csv`, or `hf://datasets/Shivansh1969/pi-sensor-log/weather_data.csv` | No: missing gives the fallback |

## Outputs
| Name | To | Shape / type | Example |
|---|---|---|---|
| History | B7 | K3 | 30 rows, 2026-04-04 … 2026-05-03 |

## Steps
1. Read the CSV from `WEATHER_HISTORY` (default: the local snapshot). Check it has the three K2 columns and at least one row.
2. Add a `Date` column, sort by it, and keep the last `HISTORY_DAYS` rows.
3. If step 1 or 2 fails for any reason, return an empty frame; B7 then uses the fallback humidity and pressure and shows no history.

## Config
| Key | Default | Why this value | Where it is set |
|---|---|---|---|
| `HISTORY_SOURCE` | `data/input/weather_data.csv` | Runs offline and in tests; set `WEATHER_HISTORY` to the `hf://` URL for live data | `src/config.py` |
| `HISTORY_DAYS` | 30 | One month on the chart | `src/config.py` |
| `FALLBACK_HUMIDITY` | 70.0 | As-is value; near Bangalore's yearly mean | `src/config.py` |
| `FALLBACK_PRESSURE` | 1009.0 | As-is value. It is a **sea-level** pressure, but the logged values are surface pressure, about 913 hPa (FN3) | `src/config.py` |

## State
None. Streamlit re-runs it on every page load.

## Errors
| Case | What happens now | What should happen | Log event |
|---|---|---|---|
| File or URL unreachable | Empty frame, warning on screen, fallback inputs | Same | `history_unavailable` |
| Old column names (`Date`, `average humidity(%)`) | Empty frame; error names the missing columns | Same; B2 renames them on its next run | `history_unavailable` |
| File has a header and no rows | Empty frame | Same | `history_unavailable` |
| Gaps in dates | The last 30 **rows**, which may span more than 30 days | Same; flagged by SC4 | `history_loaded` |

## Log events
| event | when | fields |
|---|---|---|
| `history_loaded` | step 2 | `counts.rows`, `counts.first`, `counts.last` |
| `history_unavailable` | step 3 | `counts.rows` = 0, error text |

## Code
As-is: `original/dashboard_app.py:42-59`. To-be: `src/history.py`.

## Open questions
- Should rows older than a week trigger a "data is stale" banner? Today the dashboard happily shows May data in December (FN11).
