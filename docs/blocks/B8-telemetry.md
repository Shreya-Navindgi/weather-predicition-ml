# B8 Telemetry

**Responsibility (one sentence):** write one JSON line per step of every block, and turn those lines into live performance metrics.
**Not responsible for:** deciding anything: it only records and summarises.

## Inputs
| Name | From | Shape / type | Example | Required? |
|---|---|---|---|---|
| Flow events | every block | `log.event(trace, block, step, event, counts, duration_ms, error)` | `("p-000002", "B6", 3, "rain_predicted", {"rain": 0, "p_rain": 0.31}, 4.1)` | Yes |

## Outputs
| Name | To | Shape / type | Example |
|---|---|---|---|
| Flow line | S4 | K10 | see [logs/flow.sample.jsonl](../../logs/flow.sample.jsonl) |
| Metrics | Maintainer | Streamlit page; `docs/img/metrics.png` | latency per step, predictions over time, error count |

## Steps
1. Write each event as one line to `logs/flow.jsonl`, line-buffered so a crash keeps every line already written. One `run` ID per process start, one `trace` per unit of work: `s-` start-up, `p-` a page load or headless run, `d-` a daily logger job.
2. At the end of a headless run, write `run_ended` with the exit status and total time.
3. Metrics: `metrics.py` (once, with a PNG) or `metrics_app.py` (live, re-read every 5 s) compute runs, events, error rate, median and p95 latency per step, and plot predicted temperature and rain probability in the order they were made.

## Config
| Key | Default | Why this value | Where it is set |
|---|---|---|---|
| `FLOW_LOG` | `logs/flow.jsonl` | Never committed; copy a scrubbed excerpt to `flow.sample.jsonl` | `src/config.py` |
| `REFRESH_S` | 5 | Fast enough to watch a page load land; cheap for a few thousand lines | `src/metrics_app.py` |

## State
The open log file, for the life of the process.

## Errors
| Case | What happens now | What should happen | Log event |
|---|---|---|---|
| `logs/` missing | Created | Same | none |
| Log file missing when metrics start | "No log yet" message | Same | none |
| A line from an older format | `metrics.load` fails | Skip bad lines with a count | none |

## Log events
| event | when | fields |
|---|---|---|
| `run_ended` | step 2 | `counts.exit`, `counts.days_predicted`; `duration_ms` = whole run |

## Code
`src/flowlog.py` (from the dossier template), `src/metrics.py`, `src/metrics_app.py`. None in the as-is: it only `print`ed.

## Open questions
- Should the live metrics page also show CPU temperature and memory when it runs on the Pi?
