"""Phase 4 tests: shared kitchen capacity and deadline-aware schedules."""
import pandas as pd
from optimizer import recommend_cooking


def run_tests():
    forecast = pd.DataFrame([
        {"dish_name": "Paneer", "predicted_servings": 100},
        {"dish_name": "Naan", "predicted_servings": 100},
    ])
    inventory = {"Paneer": 0, "Naan": 0}
    prep = {"Paneer": 30, "Naan": 20}
    batches = {"Paneer": 50, "Naan": 50}

    one_station = recommend_cooking(forecast, inventory, prep, batches, 40,
                                    kitchen_capacity=1)
    two_stations = recommend_cooking(forecast, inventory, prep, batches, 40,
                                     kitchen_capacity=2)
    assert one_station["scheduled_finish_min"].max() == 100
    assert two_stations["scheduled_finish_min"].max() == 50
    assert not one_station["on_time"].all()
    assert not two_stations["on_time"].all()

    small = pd.DataFrame([{"dish_name": "Paneer", "predicted_servings": 20}])
    exact = recommend_cooking(small, {"Paneer": 0}, {"Paneer": 15},
                              {"Paneer": 50}, 15, kitchen_capacity=1)
    assert exact.iloc[0]["batch_quantities"] == [20]
    assert bool(exact.iloc[0]["on_time"])

    enough = recommend_cooking(small, {"Paneer": 25}, {"Paneer": 15},
                               {"Paneer": 50}, 15, kitchen_capacity=1)
    assert int(enough.iloc[0]["batches_required"]) == 0
    assert enough.iloc[0]["recommendation"].startswith("Sufficient stock")

    try:
        recommend_cooking(small, {}, {}, kitchen_capacity=0)
        raise AssertionError("capacity=0 should fail")
    except ValueError:
        pass

    print("PASS: shared station capacity changes finish times")
    print("PASS: deadline violations are detected")
    print("PASS: final batch is partial rather than overproduced")
    print("PASS: sufficient stock creates no cooking task")
    print("PASS: invalid kitchen capacity is rejected")


if __name__ == "__main__":
    run_tests()
