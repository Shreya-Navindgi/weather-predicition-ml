# ADR-004 Store the daily log as one CSV in a Hugging Face dataset, written by GitHub Actions

**Status:** Accepted (as-is; reconstructed from `original/logger_main.py` and its README, 2026-12-09)
**Blocks:** B2, B3

## Context
The dashboard runs as a Hugging Face Space with no database, and the team wanted the log to grow without anyone's laptop or the Pi being on. The logger README calls it "data as code": every daily update is a commit in the dataset repo.

## Options
| Option | For | Against |
|---|---|---|
| A. One CSV in an HF dataset, rewritten daily by a GitHub Action (as-is) | Free; versioned; the Space reads it with `hf://`; no server | Whole-file rewrite each day; needs a token secret; GitHub pauses schedules on inactive repos |
| B. CSV on the Pi, served to the dashboard | True local station data (B1) | Pi must stay on and reachable |
| C. A hosted database | Proper queries | Cost, credentials, more to run |

## Decision
A, and let B1 feed the same CSV shape (K1) when the sensor code is added, so B3 doesn't change.

## Consequences
- The dataset stopped growing on 2026-05-03 (FN11). With A, nothing alerts when the job stops; the dashboard shows "last updated" but doesn't warn.
- At ~365 rows a year the whole-file rewrite is fine for decades.
