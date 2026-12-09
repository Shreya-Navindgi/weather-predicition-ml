# B2 Daily logger

**Responsibility (one sentence):** once a day, add yesterday's Bangalore humidity and pressure to the Hugging Face dataset that the dashboard reads.
**Not responsible for:** predicting anything, or cleaning old rows.

## Inputs
| Name | From | Shape / type | Example | Required? |
|---|---|---|---|---|
| Daily rows | S1 Open-Meteo (to-be: also B1) | K1 | `{"time": ["2026-05-03"], "relative_humidity_2m_mean": [60], "surface_pressure_mean": [911.0]}` | Yes |
| `HF_TOKEN` | GitHub secret | string, write access to the dataset | (secret) | Yes |
| Current dataset | S2 | K2 | 158 rows | No: the first run creates it |

## Outputs
| Name | To | Shape / type | Example |
|---|---|---|---|
| Updated dataset | S2 | K2 | one more row, uploaded as a new commit |

## Steps
1. Check `HF_TOKEN` is set; stop with exit status 1 if not.
2. Download `weather_data.csv` from the dataset. Rename the three pre-December-2025 column names to the current ones.
3. If the dataset didn't exist, fetch the last 30 days (a backfill); else if yesterday is already there, stop; else fetch yesterday only.
4. Append and upload the whole CSV as one commit, "Update weather data: <date>".

## Config
| Key | Default | Why this value | Where it is set |
|---|---|---|---|
| `CITY_LAT`, `CITY_LON` | 12.9716, 77.5946 | Bangalore city centre. The training data is an IMD grid cell at (12.5, 77.5), about 50 km away (FN9) | `src/config.py` |
| `BACKFILL_DAYS` | 30 | So the dashboard's 30-day chart is full on day one | `src/config.py` |
| `HTTP_TIMEOUT_S` | 20 | As-is had none: a hung API would hang the job until GitHub's 6 h limit (FN6) | `src/config.py` |
| cron | `30 0 * * *` | 00:30 UTC = 06:00 IST, after Open-Meteo has the previous Indian day | workflow YAML |

## State
None in the job. The dataset (S2) is the state.

## Errors
| Case | What happens now | What should happen | Log event |
|---|---|---|---|
| No `HF_TOKEN` | Exit 1 (as-is raised `ValueError`, also exit 1) | Same | `hf_token_missing` |
| HF Hub unreachable | Exit 1 (as-is: printed and exit **0**) | Exit 1 so the Action shows red | `hub_error` |
| Open-Meteo fails or times out | Exit 1 (as-is: printed, exit 0, a silent gap) | Exit 1; retry next day | `fetch_failed` |
| Upload fails | Exit 1 (as-is: exit 0) | Exit 1 | `upload_failed` |
| Yesterday already logged | Exit 0, nothing uploaded | Same | `already_logged` |

## Log events
| event | when | fields |
|---|---|---|
| `hf_token_missing` | step 1 | none |
| `dataset_downloaded` | step 2 | `counts.rows` |
| `dataset_missing` | step 2 | `counts.rows` = 0 |
| `hub_error` | step 2 | error text |
| `fetched` | step 3 | `counts.days`, `counts.start`, `counts.end` |
| `fetch_failed` | step 3 | `counts.days` = 0, error text |
| `already_logged` | step 3 | `counts.date` |
| `uploaded` | step 4 | `counts.rows` |
| `upload_failed` | step 4 | error text |

## Code
As-is: `original/logger_main.py` (all 135 lines; written by Shivansh). To-be: `src/logger.py`.

## Open questions
- Why does the dataset stop on 2026-05-03 (FN11)? Likely the token expired or GitHub paused the schedule; the Actions history will say.
- Should the logger also fetch `temperature_2m_max/min` and `precipitation_sum`? One line each, and it would let us score the models (FN5).
