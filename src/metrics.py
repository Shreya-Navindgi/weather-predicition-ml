"""B8 Telemetry, step 3: turn logs/flow.jsonl into performance metrics and graphs.

    python src/metrics.py                       # print the table, write docs/img/metrics.png
    python src/metrics.py logs/flow.sample.jsonl

The live version of the same graphs is metrics_app.py.
"""
import json
import sys
from pathlib import Path

import pandas as pd

import config


def load(path=config.FLOW_LOG):
    rows = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["ts"] = pd.to_datetime(df["ts"], format="ISO8601", utc=True)
    df["is_error"] = df["error"].notna()
    return df


def latency_table(df):
    """Per block and event: how many, and the median / p95 / max time in ms."""
    timed = df[df["duration_ms"] > 0]
    g = timed.groupby(["block", "event"])["duration_ms"]
    return (g.agg(n="count", median_ms="median", p95_ms=lambda s: s.quantile(0.95), max_ms="max")
             .round(1).reset_index())


def predictions(df):
    """One row per day_forecast event: the values the models produced, in order."""
    d = df[df["event"] == "day_forecast"]
    return pd.DataFrame({"ts": d["ts"], "date": [c.get("date") for c in d["counts"]],
                         "avg_temp": [c.get("avg_temp") for c in d["counts"]],
                         "p_rain": [c.get("p_rain") for c in d["counts"]]})


def summary(df):
    runs = df.groupby("run")
    ends = df[df["event"] == "run_ended"]
    return {"runs": df["run"].nunique(), "events": len(df), "errors": int(df["is_error"].sum()),
            "error_rate_pct": round(100 * df["is_error"].mean(), 1),
            "median_run_s": round(ends["duration_ms"].median() / 1000, 2) if len(ends) else None,
            "first": str(df["ts"].min()), "last": str(df["ts"].max())}


def plot(df, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    lat = latency_table(df)
    pred = predictions(df)
    fig, ax = plt.subplots(1, 3, figsize=(15, 4))
    lab = lat["block"] + " " + lat["event"]
    ax[0].barh(lab, lat["median_ms"], color="#4C78A8", label="median")
    ax[0].barh(lab, lat["p95_ms"] - lat["median_ms"], left=lat["median_ms"], color="#9ECAE9", label="to p95")
    ax[0].set_xlabel("ms"); ax[0].set_title("Latency per step"); ax[0].legend()
    if len(pred):
        x = pd.to_datetime(pred["date"])
        ax[1].plot(x, pred["avg_temp"], marker=".", color="#E45756")
        ax[1].set_title("Predicted avg temp (LSTM)"); ax[1].set_ylabel("°C")
        ax[2].plot(x, pred["p_rain"], marker=".", color="#4C78A8")
        ax[2].axhline(config.RAIN_THRESHOLD, ls="--", color="grey")
        ax[2].set_ylim(0, 1); ax[2].set_title("Rain probability (SVM)")
        for a in ax[1:]:
            a.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120)
    return out


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else config.FLOW_LOG
    out = sys.argv[2] if len(sys.argv) > 2 else config.ROOT / "docs/img/metrics.png"
    df = load(src)
    print(summary(df))
    print(latency_table(df).to_string(index=False))
    print("graph:", plot(df, out))
