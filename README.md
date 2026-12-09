# Bangalore weather prediction: LSTM temperature + SVM rain

**What it does:** predicts a day's maximum and minimum temperature (an LSTM) and whether it will rain (an SVM) for Bangalore, from the date, humidity and pressure. Shows the result on a Streamlit dashboard with a 30-day curve and a 7-day forecast, and logs every step so the pipeline's performance can be watched live.

**Why it exists:** low-cost, local weather prediction: a Raspberry Pi station with cheap sensors, plus models trained on 23 years of IMD Bangalore data (2000-2023), instead of a professional station.

**Status of the code (as-is):** two scripts by two team members, deployed and working until May 2026: a 135-line daily logger run by GitHub Actions, and a 246-line Streamlit dashboard on Hugging Face. No tests, no logs beyond `print`, no training code in either repo. They are kept unchanged in [original/](original/). This repo re-documents them as blocks with contracts, splits the dashboard so it runs without a browser, and adds flow logging, live metrics and tests. Models and screen are unchanged.

**My part:** I (Shreya R Navindgi) built the **SVM rain classifier** (block [B6](docs/blocks/B6-svm-rain.md)) and the **hardware setup**: the Raspberry Pi with the DHT11 and BMP280 sensors (block [B1](docs/blocks/B1-sensor-node.md)). The LSTM temperature model (block [B5](docs/blocks/B5-lstm-temperature.md)) was built by Shivansh Bhargav and Sanjith B; the daily logger and the dashboard code were written by Shivansh Bhargav. Final-year Project Work-2, BMS College of Engineering, 2025-26, with Anup Karkala Hegde, Sanjith B and Shivansh Bhargav, guided by Dr N Srinivasa Rao. Shivansh Bhargav and Sanjith B agreed to their work being re-documented here (2026-12-09).

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest tests                           # 18 tests, no model files needed
python src/run_pipeline.py --seed 1              # needs models/ (see docs/06); writes data/output/ and logs/
streamlit run src/app.py                         # the dashboard
streamlit run src/metrics_app.py --server.port 8502   # live performance metrics, in a second terminal
```

## Performance metrics

Every block writes a line per step to `logs/flow.jsonl`. `src/metrics_app.py` turns it into a live page (refreshes every 5 s); `src/metrics.py` draws the same graphs once. From a 15-run benchmark on real data (details in [docs/06](docs/06-run-and-test.md#performance-benchmark)):

![Latency per step, predicted temperature and rain probability](docs/img/metrics.png)

Median whole run 4.1 s, of which 2.1 s is loading the LSTM and 1.4 s is the 30-day curve (FN16); one rain prediction takes 2 ms. The rain probability stays at 15-25 % even on humid days because of a pressure-unit mismatch (FN3).

## Read in this order

| # | File | What it answers |
|---|---|---|
| 1 | [docs/01-problem.md](docs/01-problem.md) | Who it's for, the rules, how we'd know it works |
| 2 | [docs/02-architecture.md](docs/02-architecture.md) | As-is and to-be; the block IDs used everywhere |
| 3 | [docs/blocks/](docs/blocks/) | One page per block (B1-B8) |
| 4 | [docs/03-contracts.md](docs/03-contracts.md) | Every arrow: shape, example, test |
| 5 | [docs/04-flows.md](docs/04-flows.md) | Main flow and error flows, each step tied to a log event |
| 6 | [logs/flow.sample.jsonl](logs/flow.sample.jsonl) | The architecture, as it ran |
| 7 | [docs/05-decisions/](docs/05-decisions/) | Four past decisions as ADRs |
| 8 | [docs/06-run-and-test.md](docs/06-run-and-test.md), [07-risks.md](docs/07-risks.md), [08-findings.md](docs/08-findings.md) | Run and test, benchmark, risks, 16 findings |
| 9 | [data/README.md](data/README.md) | Input and output datasets |
| 10 | [docs/references/](docs/references/) | The project report and the IEEE paper (emails and university numbers blacked out) |

## Layout

```text
README.md, REVIEW.md, LICENSE (MIT, from the original logger repo)
original/                  the as-is code, unchanged: logger_main.py, dashboard_app.py
src/config.py              every tunable value, each with its reason
src/logger.py              B2 daily logger (run by .github/workflows/daily_weather.yml)
src/history.py             B3   src/features.py  B4   src/temperature.py  B5   src/rain.py  B6
src/forecast.py            B7 logic   src/app.py  B7 Streamlit UI   src/run_pipeline.py  B7 headless
src/flowlog.py             B8 flow log writer   src/metrics.py, src/metrics_app.py  B8 performance metrics
models/                    the five model files (K11)
data/input/, data/output/  datasets in and out (see data/README.md)
docs/                      01-problem … 08-findings, blocks/, 05-decisions/
docs/references/           project-report.pdf, ieee-paper.pdf
tests/                     contracts K1-K11, empty and broken inputs
logs/flow.sample.jsonl     the flow log from real runs of F1-F5
logs/benchmark.jsonl       15 real runs, for the metrics graphs
docs/img/metrics.png       the metrics graph
```

AI use: drafted with Claude (Anthropic) from the original code, the project report and the IEEE paper; every file was reviewed by me. Listed per file in the PR description.
