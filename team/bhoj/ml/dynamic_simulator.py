"""Time-based arrival and remaining-demand simulator for Bhoj.

All arrival curves and consumption assumptions in this module are transparent
simulation assumptions, not empirically calibrated wedding-arrival models.
"""
from __future__ import annotations
from pathlib import Path
import math
import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "bhoj_demand_model.joblib"


def _arrival_fraction(minutes_from_planned_serving: float, delay_min: int,
                      fog_level: int, midpoint_min: float = 30.0,
                      spread_min: float = 55.0) -> float:
    """Cumulative expected guest-arrival fraction using a shifted logistic curve.

    Time zero is the planned serving start. Baraat delay shifts the curve later;
    fog adds a smaller additional shift. The curve is clipped for numerical safety.
    """
    fog_shift = max(0, int(fog_level)) * 8.0
    x = (minutes_from_planned_serving - (midpoint_min + delay_min + fog_shift)) / spread_min
    return float(1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, x)))))


def _load_model(model_path: Path | str | None = None):
    path = Path(model_path) if model_path else MODEL_PATH
    if not path.exists():
        raise FileNotFoundError(f"Trained model not found: {path}. Run python ml/train.py first.")
    return joblib.load(path)


def simulate_event(event: dict, menu: list[dict], delay_min: int,
                   current_time_min: int, inventory: dict, prep_times: dict,
                   batch_sizes: dict | None = None, observed_arrivals: int | None = None,
                   model_path: Path | str | None = None,
                   timeline_step_min: int = 30,
                   kitchen_capacity: int = 2,
                   holding_times: dict | None = None) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Forecast full-event demand, estimate consumed/remaining demand, and optimise.

    current_time_min is minutes relative to the *planned serving start*:
    negative means serving has not started; positive means time has elapsed.
    inventory is stock currently available (not original event stock).
    """
    if not menu:
        raise ValueError("Menu must contain at least one dish.")
    if delay_min < 0 or current_time_min < -360 or current_time_min > 720:
        raise ValueError("Delay or event time is outside supported bounds.")
    if timeline_step_min <= 0:
        raise ValueError("timeline_step_min must be positive.")

    model = _load_model(model_path)
    expected_guests = max(1, int(round(event["guest_count"] * event["expected_attendance_rate"])))
    fog = int(event.get("fog_level", 0))

    # Forecast the no-delay full-event baseline. Delay is applied once, in the
    # arrival timeline below, to avoid counting the same disruption twice.
    rows = [{**event, **dish, "baraat_delay_min": 0} for dish in menu]
    features = pd.DataFrame(rows)
    total = np.maximum(0, model.predict(features)).round().astype(int)

    expected_arrived_fraction = _arrival_fraction(current_time_min, delay_min, fog)
    estimated_arrivals = int(round(expected_guests * expected_arrived_fraction))
    arrivals = expected_arrived_fraction if observed_arrivals is None else min(1.0, max(0.0, observed_arrivals / expected_guests))
    arrivals_count = estimated_arrivals if observed_arrivals is None else min(expected_guests, max(0, int(observed_arrivals)))

    # First-order consumption assumption: dish consumption scales with the
    # fraction of expected attendees who have arrived. This can be replaced
    # with observed plate counts / dish-level serving telemetry later.
    consumed_fraction = min(1.0, max(0.0, arrivals))
    forecast = pd.DataFrame({
        "dish_name": [d["dish_name"] for d in menu],
        "total_predicted_demand": total,
        "estimated_consumed": np.rint(total * consumed_fraction).astype(int),
        "remaining_predicted_demand": np.maximum(0, total - np.rint(total * consumed_fraction)).astype(int),
        "dish_popularity": [d.get("dish_popularity", np.nan) for d in menu],
    })

    # Optimise against remaining demand and current inventory.
    try:
        from .optimizer import recommend_cooking
    except ImportError:
        from optimizer import recommend_cooking
    remaining = forecast[["dish_name", "remaining_predicted_demand"]].rename(
        columns={"remaining_predicted_demand": "predicted_servings"})
    minutes_until_serving = max(0, -int(current_time_min))
    recommendations = recommend_cooking(
        remaining, inventory, prep_times, batch_sizes, minutes_until_serving,
        kitchen_capacity=kitchen_capacity, holding_times=holding_times)

    # Timeline makes the changing arrival estimate visible to the user.
    start = min(-120, int(current_time_min) - 60)
    end = max(180, int(current_time_min) + 60)
    times = list(range(start, end + 1, timeline_step_min))
    if current_time_min not in times:
        times.append(int(current_time_min))
        times.sort()
    timeline = pd.DataFrame([{
        "minutes_from_planned_serving": t,
        "estimated_arrived_guests": int(round(expected_guests * _arrival_fraction(t, delay_min, fog))),
        "arrival_fraction": _arrival_fraction(t, delay_min, fog),
    } for t in times])

    summary = {
        "expected_guests": expected_guests,
        "estimated_arrived_guests": arrivals_count,
        "arrival_fraction": round(arrivals, 4),
        "current_time_min": int(current_time_min),
        "baraat_delay_min": int(delay_min),
        "consumption_assumption": "Dish consumption is currently estimated proportional to the share of expected guests who have arrived.",
        "data_note": "Model and arrival curve use synthetic assumptions; validate with real caterer/event data before operational use.",
    }
    return forecast, recommendations, {"summary": summary, "timeline": timeline}
