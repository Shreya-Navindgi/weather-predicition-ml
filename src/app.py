"""B7 Dashboard (Streamlit UI). Run: streamlit run src/app.py

Same screen as original/dashboard_app.py; the logic now lives in forecast.py so it can be
tested and logged. Every page load is one trace in logs/flow.jsonl (B8).
"""
import datetime
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))   # streamlit runs this file as a script

import pandas as pd
import streamlit as st

import config
import forecast
from flowlog import FlowLog
from history import latest_inputs, load_history
from rain import RainModel
from temperature import ModelLoadError, TemperatureModel

st.set_page_config(page_title="Bangalore Weather Dashboard", layout="wide")


@st.cache_resource
def get_log():
    return FlowLog(app=config.APP_NAME, path=config.FLOW_LOG)   # one run ID per server start


@st.cache_resource
def get_models():
    log = get_log()
    trace = log.new_trace("s")                                   # s- = start-up
    log.event(trace, "B7", 1, "app_started", {})
    return TemperatureModel.load(log=log, trace=trace), RainModel.load(log=log, trace=trace)


log = get_log()
try:
    tmodel, rmodel = get_models()
except ModelLoadError as e:
    st.error(f"Could not load the models: {e}. See docs/06-run-and-test.md.")
    st.stop()

trace = log.new_trace("p")                                       # p- = one page load
st.title("Bangalore Weather Dashboard")
st.markdown("### Historical Analysis & AI Forecasting")

with st.spinner("Fetching latest weather data..."):
    history = load_history(log=log, trace=trace)
last_date, last_hum, last_press = latest_inputs(history)
last_date = last_date or datetime.date.today()

with st.sidebar:
    st.header("Control Panel")
    if not history.empty:
        st.info(f"Dataset last updated: {last_date}")
    st.markdown("---")
    st.markdown("**Manual override**")
    input_date = st.date_input("Predict for date", value=last_date + timedelta(days=1))
    input_humidity = st.slider("Humidity (%)", 0.0, 100.0, last_hum)
    input_pressure = st.number_input("Pressure (hPa)", 800.0, 1100.0, last_press)
    # As-is had a "Generate Forecast" button wired to nothing (FN10). Streamlit reruns on
    # every input change, so the button is dropped rather than wired.

try:
    today = forecast.predict_day(input_date, input_humidity, input_pressure, tmodel, rmodel, log, trace)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Predicted temp", f"{today['avg_temp']:.1f}°C")
    c2.metric("Min / Max", f"{today['min_temp']:.1f} / {today['max_temp']:.1f}°C")
    c3.metric("Humidity input", f"{input_humidity}%")
    if today["rain"] == 1:
        c4.metric("Rain chance", f"Likely ({today['p_rain'] * 100:.0f}%)", delta="Rainy", delta_color="inverse")
    else:
        c4.metric("Rain chance", f"Unlikely ({(1 - today['p_rain']) * 100:.0f}%)", delta="Clear")
    st.markdown(f"**Suggestion:** {forecast.suggestion(today['avg_temp'], today['rain'] == 1)}")
    st.divider()

    st.subheader("30-day model curve + 7-day forecast")
    st.caption("The history line is the model's output for past days, not measured temperature.")
    past = forecast.history_curve(history, tmodel, rmodel, log, trace) if not history.empty else []
    week = forecast.forecast_week(input_date, input_humidity, input_pressure, tmodel, rmodel, log=log, trace=trace)
    chart = pd.DataFrame([{"Date": d["date"], "Model (past)": d["avg_temp"]} for d in past] +
                         [{"Date": d["date"], "Forecast": d["avg_temp"]} for d in week]).set_index("Date")
    st.line_chart(chart)

    st.write("### Next 7 days")
    st.dataframe(pd.DataFrame([{"Date": d["date"].isoformat(), "Avg temp (°C)": round(d["avg_temp"], 1),
                                "Rain probability": f"{d['p_rain'] * 100:.0f}%"} for d in week]),
                 use_container_width=True, hide_index=True)
except Exception as e:
    log.event(trace, "B7", 2, "forecast_failed", {}, error=f"{type(e).__name__}: {e}")
    st.error(f"An error occurred: {e}")
