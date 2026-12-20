"""Compatibility wrapper for the original static scenario interface."""
from pathlib import Path
import joblib
import pandas as pd
try:
    from .optimizer import recommend_cooking
except ImportError:
    from optimizer import recommend_cooking

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "bhoj_demand_model.joblib"


def run_scenario(event: dict, menu: list[dict], delay_min: int,
                 inventory: dict, prep_times: dict, batch_sizes: dict | None = None,
                 minutes_until_serving: int = 60) -> pd.DataFrame:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Trained model not found: {MODEL_PATH}. Run python ml/train.py first.")
    model = joblib.load(MODEL_PATH)
    rows = [{**event, **dish, "baraat_delay_min": delay_min} for dish in menu]
    frame = pd.DataFrame(rows)
    frame["predicted_servings"] = model.predict(frame).clip(min=0).round().astype(int)
    return recommend_cooking(frame[["dish_name", "predicted_servings"]], inventory,
                             prep_times, batch_sizes, minutes_until_serving)
