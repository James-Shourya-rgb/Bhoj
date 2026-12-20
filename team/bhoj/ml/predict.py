"""Example inference for a new wedding menu."""
from pathlib import Path
import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "bhoj_demand_model.joblib"


def predict_menu(event: dict, menu: list[dict]) -> pd.DataFrame:
    model = joblib.load(MODEL_PATH)
    rows = [{**event, **dish} for dish in menu]
    frame = pd.DataFrame(rows)
    frame["predicted_servings"] = model.predict(frame)
    frame["predicted_servings"] = frame["predicted_servings"].clip(lower=0).round().astype(int)
    return frame[["dish_name", "predicted_servings"]]


if __name__ == "__main__":
    event = {"guest_count": 500, "expected_attendance_rate": 0.86,
             "event_start_hour": 20, "meal_type": "dinner",
             "temperature_c": 9, "fog_level": 2, "baraat_delay_min": 60}
    menu = [
        {"dish_name": "Paneer Butter Masala", "dish_category": "main_course", "dish_popularity": 0.90, "is_vegetarian": 1},
        {"dish_name": "Dal Makhani", "dish_category": "main_course", "dish_popularity": 0.78, "is_vegetarian": 1},
        {"dish_name": "Butter Naan", "dish_category": "bread", "dish_popularity": 0.88, "is_vegetarian": 1},
        {"dish_name": "Gulab Jamun", "dish_category": "dessert", "dish_popularity": 0.91, "is_vegetarian": 1},
    ]
    print(predict_menu(event, menu).to_string(index=False))
