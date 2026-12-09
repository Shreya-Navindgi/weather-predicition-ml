# 07 Risks

## Privacy

- **No personal data in the system.** Every row is a date and a weather value for a city; the flow log holds dates, numbers and trace IDs only. No user accounts, no location of any user.
- **The team.** Team members' names appear in the README's credits, with their agreement. The report and the paper are in `docs/references/` with every email address and university number (USN) blacked out; no phone numbers appear in them.
- **Secrets.** `HF_TOKEN` lives only in GitHub Actions secrets and is read from the environment (`src/logger.py`, B2 step 1). No `.env` file; `.gitignore` excludes one. This repo was started from a clean copy, not a fork, so the original history is not carried over.
- **Third-party data.** The Open-Meteo snapshot is open data (CC BY 4.0, attribution: Open-Meteo.com). The IMD dataset, if added, must keep IMD's terms; check them before committing the CSV publicly.

- **The IEEE paper.** If it is accepted by an IEEE conference, IEEE's copyright policy allows the authors to post their accepted version; check the conference's rules before sharing the repo publicly.

## Technical risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| A new scikit-learn or Keras can't load the model files (FN8) | High over a year | Dashboard down | Pin versions; keep training code to re-export |
| Pressure on a different scale from training (FN3) | Unknown | Every rain prediction wrong | Check the training CSV; unit in K1 |
| Logger silently stops (FN11) | Already happened | Stale inputs shown as current | Exit 1 on failure (done); "data is stale" banner |
| GitHub pauses scheduled workflows after 60 days with no repo activity | High for a finished student project | Same as above | A monthly keep-alive commit, or run B2 on the Pi with cron |
| Users trust the 7-day forecast, which is a random walk (FN2) | Medium | Wrong plans | Label it; use real forecast inputs |
| Accuracy is unmeasured (SC1, SC2) | Certain today | Claims in the report can't be backed | Hold out 2023; log measured temperature and rain (FN5) |
| DHT11 accuracy is ±5 % RH, ±2 °C | Certain | Noisy B1 inputs | Daily averaging (B1 step 4); BME280 or SHT31 as an upgrade |

## Safety

Not for decisions where a wrong forecast is dangerous (flood, heat-stroke or crop-loss warnings). The dashboard should say so on screen.
