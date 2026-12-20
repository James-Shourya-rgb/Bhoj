"""Small deterministic smoke tests for the dynamic simulator."""
from dynamic_simulator import simulate_event

EVENT = {"guest_count": 500, "expected_attendance_rate": 0.86,
         "event_start_hour": 20, "meal_type": "dinner",
         "temperature_c": 9, "fog_level": 2}
MENU = [
    {"dish_name": "Paneer Butter Masala", "dish_category": "main_course", "dish_popularity": .90, "is_vegetarian": 1},
    {"dish_name": "Dal Makhani", "dish_category": "main_course", "dish_popularity": .78, "is_vegetarian": 1},
    {"dish_name": "Butter Naan", "dish_category": "bread", "dish_popularity": .88, "is_vegetarian": 1},
    {"dish_name": "Gulab Jamun", "dish_category": "dessert", "dish_popularity": .91, "is_vegetarian": 1},
]
INVENTORY = {"Paneer Butter Masala": 80, "Dal Makhani": 120, "Butter Naan": 150, "Gulab Jamun": 60}
PREP = {"Paneer Butter Masala": 45, "Dal Makhani": 35, "Butter Naan": 10, "Gulab Jamun": 20}
BATCH = {"Paneer Butter Masala": 25, "Dal Makhani": 30, "Butter Naan": 40, "Gulab Jamun": 25}


def run(time, delay=90, observed=None):
    return simulate_event(EVENT, MENU, delay, time, INVENTORY, PREP, BATCH, observed)


def test_remaining_demand_falls_as_event_progresses():
    early, _, _ = run(-30)
    late, _, _ = run(120)
    assert early["remaining_predicted_demand"].sum() > late["remaining_predicted_demand"].sum()


def test_delay_shifts_arrival_progress_later():
    _, _, no_delay = run(30, delay=0)
    _, _, delayed = run(30, delay=120)
    assert no_delay["summary"]["estimated_arrived_guests"] > delayed["summary"]["estimated_arrived_guests"]


def test_observed_arrivals_override_estimate():
    _, _, details = run(60, observed=300)
    assert details["summary"]["estimated_arrived_guests"] == 300


def test_inventory_recommendations_use_remaining_demand():
    forecast, recommendations, _ = run(120)
    assert (forecast["remaining_predicted_demand"] >= 0).all()
    assert (recommendations["additional_to_prepare"] >= 0).all()
    assert set(recommendations["dish_name"]) == set(forecast["dish_name"])


if __name__ == "__main__":
    for test in [test_remaining_demand_falls_as_event_progresses,
                 test_delay_shifts_arrival_progress_later,
                 test_observed_arrivals_override_estimate,
                 test_inventory_recommendations_use_remaining_demand]:
        test()
        print(f"PASS {test.__name__}")
