import streamlit as st
import pandas as pd
import numpy as np
from tensorflow.keras.models import load_model
import joblib
import datetime
from datetime import timedelta
import random

# --- Page Configuration ---
st.set_page_config(
    page_title="Bangalore Weather Dashboard",
    page_icon="☀️🌧️",
    layout="wide"
)

# --- 1. Load Models Function ---
@st.cache_resource
def load_all_models():
    try:
        # Load Temperature Model & Scalers
        t_model = load_model('saved_model.keras')
        t_scaler_X = joblib.load('scaler_X.pkl')
        t_scaler_y = joblib.load('scaler_y.pkl')

        # Load Rainfall Model & Scalers
        r_model = joblib.load('svm_model.joblib')
        r_scaler = joblib.load('scaler.joblib')

        return t_model, t_scaler_X, t_scaler_y, r_model, r_scaler
    except Exception as e:
        st.error(f"Error loading models: {e}")
        return None, None, None, None, None

# Load them into variables
temp_model, temp_scaler_X, temp_scaler_y, rain_model, rain_scaler = load_all_models()

if temp_model is None:
    st.stop()

# --- 2. Live & Historical Data Function ---
def get_historical_data():
    """Fetches the last 30 days of data from Hugging Face."""
    try:
        dataset_url = "hf://datasets/Shivansh1969/pi-sensor-log/weather_data.csv"
        df = pd.read_csv(dataset_url)

        # Ensure correct column names
        # Expected: Date_Time, Humidity_Percent, Pressure_hPa
        df['Date'] = pd.to_datetime(df['Date_Time']).dt.date
        df = df.sort_values(by='Date')

        # Get last 30 days
        last_30_days = df.tail(30).copy()
        return last_30_days
    except Exception as e:
        # Fallback if offline or error
        st.warning(f"Could not fetch history: {e}")
        return pd.DataFrame()

# --- Helper Function for Prediction ---
def get_prediction(date_obj, humidity, pressure):
    # A. Temperature Prediction (LSTM)
    day_of_year = date_obj.timetuple().tm_yday
    day_sin = np.sin(2 * np.pi * day_of_year / 365.25)
    day_cos = np.cos(2 * np.pi * day_of_year / 365.25)

    # Model expects: [day_sin, day_cos, humidity] in shape (1, 1, 3)
    temp_input = np.array([[day_sin, day_cos, humidity]])
    temp_input_scaled = temp_scaler_X.transform(temp_input)
    temp_input_reshaped = temp_input_scaled.reshape((1, 1, 3))

    temp_pred_scaled = temp_model.predict(temp_input_reshaped, verbose=0)
    temp_actual = temp_scaler_y.inverse_transform(temp_pred_scaled)

    max_temp = temp_actual[0, 0]
    min_temp = temp_actual[0, 1]
    avg_temp = (max_temp + min_temp) / 2

    # B. Rainfall Prediction (SVM)
    rain_input = np.array([[day_of_year, avg_temp, humidity, pressure]])
    rain_input_scaled = rain_scaler.transform(rain_input)

    rain_pred_class = rain_model.predict(rain_input_scaled)[0]
    rain_prob = rain_model.predict_proba(rain_input_scaled)[0]

    return {
        "date": date_obj,
        "max_temp": max_temp,
        "min_temp": min_temp,
        "avg_temp": avg_temp,
        "rain_class": rain_pred_class,
        "rain_prob": rain_prob
    }

# --- 3. Suggestion Generator Function ---
def get_weather_suggestion(temp, is_raining):
    suggestions = []
    if is_raining:
        if temp >= 30:
            suggestions = ["It's humid! Wear breathable fabrics.", "Carry an umbrella, dress light.", "Hydrate well!"]
        elif 20 <= temp < 30:
            suggestions = ["Perfect weather for filter coffee!", "Carry a light raincoat.", "Roads might be slippery."]
        else:
            suggestions = ["It's chilly and wet! Wear a jacket.", "Keep warm with hot soup.", "Avoid getting wet."]
    else:
        if temp >= 30:
            suggestions = ["Stay hydrated!", "Use sunscreen.", "Wear light clothing."]
        elif 20 <= temp < 30:
            suggestions = ["Perfect weather for a walk!", "Great day for outdoor dining.", "Open the windows."]
        else:
            suggestions = ["Wear a sweater.", "Lip balm is your friend.", "Good weather for a warm shower."]

    if not suggestions: return "Enjoy the weather!"
    return random.choice(suggestions)

# --- Application UI ---
st.title("☀️🌧️ Bangalore Weather Dashboard")
st.markdown("### Historical Analysis & AI Forecasting")

# --- Fetch Data Section ---
with st.spinner("Fetching latest weather data..."):
    history_df = get_historical_data()

last_date = datetime.date.today()
last_hum = 70.0
last_press = 1009.0

if not history_df.empty:
    latest_entry = history_df.iloc[-1]
    last_date = latest_entry['Date']
    last_hum = float(latest_entry['Humidity_Percent'])
    last_press = float(latest_entry['Pressure_hPa'])

# --- Sidebar ---
with st.sidebar:
    st.header("Control Panel")
    if not history_df.empty:
        st.info(f"Dataset Last Updated: {last_date}")

    st.markdown("---")
    st.markdown("**Manual Override**")
    # Default to tomorrow relative to the dataset
    default_pred_date = last_date + timedelta(days=1)

    input_date = st.date_input("Predict For Date", value=default_pred_date)
    input_humidity = st.slider("Humidity (%)", 0.0, 100.0, last_hum)
    input_pressure = st.number_input("Pressure (hPa)", 900.0, 1100.0, last_press)

    run_btn = st.button("Generate Forecast")

# --- Main Dashboard Logic ---
# Defaults to running on load
try:
    # 1. Prediction for Selected Date (Single Day)
    current_pred = get_prediction(input_date, input_humidity, input_pressure)

    col1, col2, col3, col4 = st.columns(4)
    with col1: st.metric("Predicted Temp", f"{current_pred['avg_temp']:.1f}°C")
    with col2: st.metric("Min / Max", f"{current_pred['min_temp']:.1f} / {current_pred['max_temp']:.1f}°C")
    with col3: st.metric("Humidity Input", f"{input_humidity}%")
    with col4:
        if current_pred['rain_class'] == 1:
            rain_conf = current_pred['rain_prob'][1] * 100
            st.metric("Rain Chance", f"Likely ({rain_conf:.0f}%)", delta="Rainy", delta_color="inverse")
        else:
            rain_conf = current_pred['rain_prob'][0] * 100
            st.metric("Rain Chance", f"Unlikely ({rain_conf:.0f}%)", delta="Clear")

    st.markdown(f"**💡 Suggestion:** {get_weather_suggestion(current_pred['avg_temp'], current_pred['rain_class'] == 1)}")
    st.divider()

    # --- 2. 30-Day History + 7-Day Forecast ---
    st.subheader("📈 30-Day History + 7-Day Future Trend")

    # A. Prepare Historical Data (Loop through last 30 days)
    chart_history = pd.DataFrame()
    if not history_df.empty:
        reconstructed_temps = []
        for _, row in history_df.iterrows():
            # Run model on PAST data to reconstruct the temperature curve
            p = get_prediction(row['Date'], row['Humidity_Percent'], row['Pressure_hPa'])
            reconstructed_temps.append(p['avg_temp'])

        chart_history = pd.DataFrame({
            "Date": history_df['Date'],
            "Avg Temp (°C)": reconstructed_temps,
            "Type": "History"
        })

    # B. Generate 7-Day Forecast (Smart Loop)
    forecast_data = []

    # Start inputs from the last known data point to ensure smooth transition
    curr_hum = input_humidity
    curr_press = input_pressure

    # Start forecasting from the selected date
    start_forecast_date = input_date

    for i in range(7):
        future_date = start_forecast_date + timedelta(days=i)

        # Add small random trends
        curr_hum += random.uniform(-2.0, 2.0)
        curr_hum = max(0, min(100, curr_hum))
        curr_press += random.uniform(-1.0, 1.0)

        pred = get_prediction(future_date, curr_hum, curr_press)

        forecast_data.append({
            "Date": future_date,
            "Avg Temp (°C)": pred['avg_temp'],
            "Type": "Forecast"
        })

    df_forecast = pd.DataFrame(forecast_data)

    # C. Combine and Plot
    if not chart_history.empty:
        combined_df = pd.concat([chart_history, df_forecast], ignore_index=True)
    else:
        combined_df = df_forecast

    combined_df.set_index("Date", inplace=True)

    # Plotting
    st.line_chart(combined_df[["Avg Temp (°C)"]], color=["#FF4B4B"])

    # D. Show Forecast Table
    st.write("### 📅 Next 7 Days Detailed Forecast")

    # Format for display
    display_df = df_forecast.copy()
    display_df['Date'] = display_df['Date'].apply(lambda x: x.strftime('%Y-%m-%d'))

    st.dataframe(
        display_df[["Date", "Avg Temp (°C)"]].style.format({
            "Avg Temp (°C)": "{:.1f}"
        }),
        use_container_width=True,
        hide_index=True
    )

except Exception as e:
    st.error(f"An error occurred: {e}")
