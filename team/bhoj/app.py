"""Bhoj: dynamic winter-wedding food demand and kitchen simulator."""
import sys
from pathlib import Path
import streamlit as st
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "ml"))
from dynamic_simulator import simulate_event

st.set_page_config(page_title="Bhoj | Wedding Food Intelligence", page_icon="🍲", layout="wide")
st.title("🍲 Bhoj")
st.subheader("Right Food. Right Quantity. Right Time.")
st.caption("Dynamic winter-wedding forecasting · Research/demo using synthetic training data")

with st.sidebar:
    st.header("Wedding scenario")
    guests = st.number_input("Invited guests", 50, 5000, 500, 25)
    attendance = st.slider("Expected attendance", 0.50, 1.00, 0.86, 0.01)
    temperature = st.slider("Temperature (°C)", -5, 30, 9)
    fog = st.select_slider("Fog level", options=[0, 1, 2, 3], value=2,
                           format_func=lambda x: ["Clear", "Light", "Moderate", "Dense"][x])
    delay = st.slider("Baraat delay (minutes)", 0, 180, 90, 15)
    current_time = st.slider("Current time relative to planned serving start (minutes)", -120, 240, 30, 5,
                             help="Negative: serving has not started. Positive: minutes since planned serving start.")
    kitchen_capacity = st.number_input("Parallel kitchen stations / teams", 1, 12, 2,
                                       help="Maximum number of batches that can cook at the same time.")
    use_observed = st.checkbox("Enter actual guest arrivals", value=False)
    observed_arrivals = st.number_input("Guests arrived so far", 0, int(guests), min(200, int(guests * attendance)), 10) if use_observed else None

st.markdown("### Menu and current kitchen stock")
st.caption("Enter stock currently available in the kitchen, not the original stock before serving.")
menu_defaults = [
    ("Paneer Butter Masala", "main_course", .90, 1, 80, 45, 25, 90),
    ("Dal Makhani", "main_course", .78, 1, 120, 35, 30, 120),
    ("Butter Naan", "bread", .88, 1, 150, 10, 40, 20),
    ("Gulab Jamun", "dessert", .91, 1, 60, 20, 25, 180),
]
rows = []
for name, cat, pop, veg, stock, prep, batch, holding in menu_defaults:
    c1, c2, c3, c4, c5 = st.columns([2.1, 1, 1, 1, 1])
    c1.write(f"**{name}**")
    stock = c2.number_input("Current stock", 0, 5000, stock, key=f"stock_{name}")
    prep = c3.number_input("Batch prep min", 0, 240, prep, key=f"prep_{name}")
    batch = c4.number_input("Batch size", 1, 500, batch, key=f"batch_{name}")
    holding = c5.number_input("Safe hold min", 1, 360, holding, key=f"hold_{name}")
    rows.append({"dish_name": name, "dish_category": cat, "dish_popularity": pop,
                 "is_vegetarian": veg, "inventory": stock, "prep_time_min": prep,
                 "batch_size": batch, "holding_time_min": holding})

if st.button("Simulate wedding and update kitchen plan", type="primary", use_container_width=True):
    event = {"guest_count": int(guests), "expected_attendance_rate": float(attendance),
             "event_start_hour": 20, "meal_type": "dinner", "temperature_c": float(temperature),
             "fog_level": int(fog)}
    inventory = {r["dish_name"]: r["inventory"] for r in rows}
    prep = {r["dish_name"]: r["prep_time_min"] for r in rows}
    batches = {r["dish_name"]: r["batch_size"] for r in rows}
    menu = [{k: r[k] for k in ("dish_name", "dish_category", "dish_popularity", "is_vegetarian")} for r in rows]
    try:
        forecast, recommendations, details = simulate_event(
            event, menu, int(delay), int(current_time), inventory, prep, batches,
            observed_arrivals=None if observed_arrivals is None else int(observed_arrivals),
            kitchen_capacity=int(kitchen_capacity),
            holding_times={r["dish_name"]: r["holding_time_min"] for r in rows})
        summary = details["summary"]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Expected guests", f"{summary['expected_guests']:,}")
        m2.metric("Estimated arrived", f"{summary['estimated_arrived_guests']:,}")
        m3.metric("Arrival progress", f"{summary['arrival_fraction']:.0%}")
        m4.metric("Baraat delay", f"{summary['baraat_delay_min']} min")

        st.markdown("### Demand remaining by dish")
        st.dataframe(forecast, use_container_width=True, hide_index=True)
        st.markdown("### Updated kitchen recommendations")
        st.dataframe(recommendations, use_container_width=True, hide_index=True)
        st.metric("Additional servings to prepare", f"{int(recommendations['additional_to_prepare'].sum()):,}")
        st.markdown("### Shared-kitchen schedule")
        st.caption("T+0 means now. Stations run in parallel; the final batch can be smaller than the configured batch size.")
        schedule_cols = ["dish_name", "batches_required", "batch_quantities",
                         "station_assignments", "scheduled_start_min", "scheduled_finish_min",
                         "finish_slack_min", "on_time"]
        st.dataframe(recommendations[schedule_cols], use_container_width=True, hide_index=True)
        late = recommendations[~recommendations["on_time"]]
        if not late.empty:
            st.error("Some batches cannot finish before serving with the current kitchen capacity. Add stations, reduce batch time, or prioritise menu items.")
        else:
            st.success("All required batches fit before the serving deadline under the configured assumptions.")
        st.markdown("### Guest arrival timeline")
        chart = details["timeline"].set_index("minutes_from_planned_serving")[["estimated_arrived_guests"]]
        st.line_chart(chart)
        st.caption("Timeline x-axis: minutes relative to planned serving start; negative values are before the planned start.")
        st.info(summary["consumption_assumption"])
        st.warning(summary["data_note"])
    except Exception as exc:
        st.error(f"Could not run simulation: {exc}")
else:
    st.info("Set the wedding conditions and current kitchen stock, then run the simulation.")
