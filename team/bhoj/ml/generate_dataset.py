"""Generate a transparent synthetic wedding-food demand dataset for Bhoj.

Each row represents one dish at one wedding. The target is total servings
consumed over the event. This is simulated data, not measured catering data.
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "wedding_demand.csv"

DISHES = [
    # name, category, popularity (0-1), vegetarian, base take-rate
    ("Paneer Butter Masala", "main_course", 0.90, 1, 0.48),
    ("Dal Makhani", "main_course", 0.78, 1, 0.38),
    ("Shahi Paneer", "main_course", 0.72, 1, 0.34),
    ("Chicken Curry", "main_course", 0.82, 0, 0.43),
    ("Veg Biryani", "rice", 0.76, 1, 0.42),
    ("Jeera Rice", "rice", 0.63, 1, 0.31),
    ("Butter Naan", "bread", 0.88, 1, 0.82),
    ("Gulab Jamun", "dessert", 0.91, 1, 0.57),
    ("Ice Cream", "dessert", 0.74, 1, 0.39),
    ("Salad", "starter_side", 0.46, 1, 0.22),
    ("Paneer Tikka", "starter", 0.80, 1, 0.37),
    ("Hara Bhara Kebab", "starter", 0.58, 1, 0.27),
]


def generate(n_events: int = 1200, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for event_num in range(n_events):
        guest_count = int(rng.integers(150, 1601))
        expected_attendance = float(np.clip(rng.normal(0.84, 0.07), 0.60, 0.99))
        start_hour = int(rng.choice([18, 19, 20, 21], p=[0.12, 0.38, 0.36, 0.14]))
        temperature = float(np.clip(rng.normal(12, 5), 1, 25))
        fog_level = int(rng.choice([0, 1, 2, 3], p=[0.30, 0.30, 0.25, 0.15]))
        delay = int(np.clip(rng.gamma(2.0, 18.0) + fog_level * 8, 0, 150))
        meal_type = "dinner" if start_hour >= 18 else "lunch"
        # Delay/fog slightly reduce the fraction arriving during the planned
        # serving window. This is an explicit simulation assumption.
        arrival_factor = np.clip(1.0 - delay / 900.0 - fog_level * 0.012, 0.72, 1.0)
        effective_guests = guest_count * expected_attendance * arrival_factor
        event_id = f"W{event_num + 1:05d}"

        # Vary menu composition per wedding so the model sees different menus.
        chosen = rng.choice(len(DISHES), size=int(rng.integers(7, 11)), replace=False)
        for idx in chosen:
            name, category, popularity, vegetarian, base_rate = DISHES[idx]
            preference_shift = rng.normal(0, 0.045)
            dish_rate = np.clip(base_rate * (0.78 + 0.44 * popularity) + preference_shift, 0.08, 0.95)
            # Cold weather modestly increases hot-food demand; dessert gets a
            # small decrease. These are synthetic assumptions, not findings.
            weather_factor = 1.0
            if category in {"main_course", "bread", "rice", "starter"}:
                weather_factor += max(0, 15 - temperature) * 0.006
            elif category == "dessert":
                weather_factor -= max(0, 15 - temperature) * 0.002
            demand = effective_guests * dish_rate * weather_factor
            servings = max(0, int(round(demand + rng.normal(0, max(4, demand * 0.055)))))
            rows.append({
                "event_id": event_id,
                "guest_count": guest_count,
                "expected_attendance_rate": round(expected_attendance, 3),
                "dish_name": name,
                "dish_category": category,
                "dish_popularity": round(float(popularity), 2),
                "is_vegetarian": vegetarian,
                "event_start_hour": start_hour,
                "meal_type": meal_type,
                "temperature_c": round(temperature, 1),
                "fog_level": fog_level,
                "baraat_delay_min": delay,
                "predicted_servings": servings,
            })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = generate()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"Saved {len(df):,} rows to {OUT}")
    print(df.head().to_string(index=False))
    print("\nTarget summary:\n", df["predicted_servings"].describe())
