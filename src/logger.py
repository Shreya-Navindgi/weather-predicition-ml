"""B2 Daily logger: once a day, fetch yesterday's Bangalore humidity and pressure from
Open-Meteo and append it to the Hugging Face dataset that B3 reads.

Run by .github/workflows/daily_weather.yml at 06:00 IST. As-is: original/logger_main.py
(behaviour unchanged except: HTTP timeout, exit status 1 on failure, flow logging).
"""
import datetime
import os
import sys
from io import StringIO

import pandas as pd
import requests

import config
from flowlog import FlowLog

OPEN_METEO = "https://archive-api.open-meteo.com/v1/archive"
RENAME_OLD = {"Date": "Date_Time", "average humidity(%)": "Humidity_Percent",   # files written
              "average pressure(hPa)": "Pressure_hPa"}                          # before 27 Dec 2025


def fetch_days(start, end, log=None, trace=None):
    """B2.3. Daily mean humidity and surface pressure for [start, end]. Returns K1 rows.
    Surface pressure (~913 hPa at Bangalore's ~920 m), not sea-level pressure (FN3).
    Temperature and rain are not requested, so nothing can check the models later (FN5)."""
    t = log.timer() if log else None
    params = {"latitude": config.CITY_LAT, "longitude": config.CITY_LON,
              "start_date": str(start), "end_date": str(end),
              "daily": ["relative_humidity_2m_mean", "surface_pressure_mean"],
              "timezone": config.TIMEZONE}
    try:
        r = requests.get(OPEN_METEO, params=params, timeout=config.HTTP_TIMEOUT_S)
        r.raise_for_status()
        d = r.json()["daily"]
        df = pd.DataFrame({"Date_Time": d["time"], "Humidity_Percent": d["relative_humidity_2m_mean"],
                           "Pressure_hPa": d["surface_pressure_mean"]})
    except Exception as e:
        if log:
            log.event(trace, "B2", 3, "fetch_failed", {"days": 0}, duration_ms=t(),
                      error=f"{type(e).__name__}: {e}")
        return pd.DataFrame()
    if log:
        log.event(trace, "B2", 3, "fetched", {"days": len(df), "start": str(start), "end": str(end)},
                  duration_ms=t())
    return df


def main(today=None):
    log = FlowLog(app="weather-logger", path=config.FLOW_LOG)
    trace = log.new_trace("d")                                    # d- = one daily job
    token = os.getenv("HF_TOKEN")
    # B2.1 the token comes from the GitHub secret; never from a file in the repo.
    if not token:
        log.event(trace, "B2", 1, "hf_token_missing", {}, error="HF_TOKEN is not set")
        print("error: HF_TOKEN not set (GitHub secret)", file=sys.stderr)
        return 1                                                  # as-is raised; same exit 1
    from huggingface_hub import HfApi, hf_hub_download
    from huggingface_hub.utils import EntryNotFoundError, RepositoryNotFoundError

    yesterday = (today or datetime.date.today()) - datetime.timedelta(days=1)
    # B2.2 download the current dataset, if there is one.
    t = log.timer()
    try:
        path = hf_hub_download(repo_id=config.HF_DATASET_REPO, filename=config.HF_FILENAME,
                               repo_type="dataset", token=token)
        existing = pd.read_csv(path).rename(columns=RENAME_OLD)
        log.event(trace, "B2", 2, "dataset_downloaded", {"rows": len(existing)}, duration_ms=t())
    except (RepositoryNotFoundError, EntryNotFoundError):
        existing = None
        log.event(trace, "B2", 2, "dataset_missing", {"rows": 0}, duration_ms=t())
    except Exception as e:
        log.event(trace, "B2", 2, "hub_error", {}, duration_ms=t(), error=f"{type(e).__name__}: {e}")
        return 1                                                  # as-is returned 0 here (FN6)

    # B2.3 fetch: 30 days on the first run, else yesterday only.
    if existing is None:
        final = fetch_days(yesterday - datetime.timedelta(days=config.BACKFILL_DAYS), yesterday, log, trace)
    else:
        if str(yesterday) in existing["Date_Time"].astype(str).values:
            log.event(trace, "B2", 3, "already_logged", {"date": str(yesterday)})
            return 0
        new = fetch_days(yesterday, yesterday, log, trace)
        final = pd.concat([existing, new], ignore_index=True) if not new.empty else new
    if final.empty:
        return 1                                                  # as-is returned 0: a silent gap (FN6)

    # B2.4 upload the whole CSV back. One file, rewritten daily: fine at ~365 rows a year.
    t = log.timer()
    buf = StringIO()
    final.to_csv(buf, index=False)
    try:
        HfApi(token=token).upload_file(path_or_fileobj=buf.getvalue().encode(), path_in_repo=config.HF_FILENAME,
                                       repo_id=config.HF_DATASET_REPO, repo_type="dataset",
                                       commit_message=f"Update weather data: {yesterday}")
    except Exception as e:
        log.event(trace, "B2", 4, "upload_failed", {}, duration_ms=t(), error=f"{type(e).__name__}: {e}")
        return 1
    log.event(trace, "B2", 4, "uploaded", {"rows": len(final)}, duration_ms=t())
    return 0


if __name__ == "__main__":
    sys.exit(main())
