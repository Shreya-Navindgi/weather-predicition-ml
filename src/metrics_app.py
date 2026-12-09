"""B8 Telemetry, step 3, live: a performance dashboard that re-reads logs/flow.jsonl every
few seconds while the weather dashboard (app.py) or run_pipeline.py is writing to it.

    streamlit run src/metrics_app.py --server.port 8502
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import streamlit as st

import config
import metrics

REFRESH_S = 5     # often enough to watch a page load land; cheap for a log of a few thousand lines

st.set_page_config(page_title="Weather pipeline: live metrics", layout="wide")
st.title("Weather pipeline: live performance metrics")
path = st.sidebar.text_input("Flow log", config.FLOW_LOG)


@st.fragment(run_every=REFRESH_S)
def live():
    if not Path(path).exists():
        st.info(f"No log yet at {path}. Open the weather dashboard or run src/run_pipeline.py.")
        return
    df = metrics.load(path)
    if df.empty:
        st.info("The log is empty.")
        return
    s = metrics.summary(df)
    c = st.columns(5)
    c[0].metric("Runs", s["runs"])
    c[1].metric("Events", s["events"])
    c[2].metric("Errors", s["errors"], f"{s['error_rate_pct']} %", delta_color="inverse")
    c[3].metric("Median run", f"{s['median_run_s']} s" if s["median_run_s"] is not None else "–")
    c[4].metric("Last event", str(df["ts"].max().tz_convert(config.TIMEZONE).strftime("%H:%M:%S")))

    left, right = st.columns(2)
    lat = metrics.latency_table(df)
    left.subheader("Latency per step (ms)")
    left.bar_chart(lat.assign(step=lat["block"] + " " + lat["event"]).set_index("step")[["median_ms", "p95_ms"]],
                   horizontal=True)
    right.subheader("Model latency over time (ms)")
    model = df[df["event"].isin(["temp_predicted", "rain_predicted"])]
    if len(model):
        right.line_chart(model.pivot_table(index="ts", columns="block", values="duration_ms"))

    pred = metrics.predictions(df)
    if len(pred):
        a, b = st.columns(2)
        a.subheader("Predicted avg temp (°C)")
        a.line_chart(pred.set_index("ts")["avg_temp"])
        b.subheader("Rain probability (SVM)")
        b.line_chart(pred.set_index("ts")["p_rain"])

    st.subheader("Errors")
    errs = df[df["is_error"]][["ts", "block", "step", "event", "error"]]
    st.dataframe(errs.tail(20), hide_index=True, use_container_width=True) if len(errs) else st.success("None")
    st.caption(f"Refreshes every {REFRESH_S} s.")


live()
