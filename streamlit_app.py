import streamlit as st

st.set_page_config(page_title="Health Plus", page_icon="💚", layout="wide")

st.title("Health Plus")
st.write("A simple starting point for tracking your daily wellness.")

st.subheader("Daily check-in")
water_glasses = st.number_input(
    "Glasses of water today",
    min_value=0,
    max_value=30,
    value=0,
    step=1,
)
sleep_hours = st.number_input(
    "Hours of sleep last night",
    min_value=0.0,
    max_value=24.0,
    value=0.0,
    step=0.5,
)

left, right = st.columns(2)
left.metric("Water", f"{water_glasses} glasses")
right.metric("Sleep", f"{sleep_hours:g} hours")

st.caption("Use this check-in for personal tracking; it is not medical advice.")
