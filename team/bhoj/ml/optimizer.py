"""Shared-kitchen, deadline-aware batch scheduling for Bhoj."""
from __future__ import annotations

from math import ceil
import pandas as pd


def recommend_cooking(
    forecast: pd.DataFrame,
    inventory: dict,
    prep_times: dict,
    batch_sizes: dict | None = None,
    minutes_until_serving: int = 60,
    kitchen_capacity: int = 2,
    holding_times: dict | None = None,
) -> pd.DataFrame:
    """Plan additional cooking across a limited number of parallel kitchen stations.

    Each batch occupies one station for its configured prep duration. The
    scheduler uses a deterministic priority order (shorter safe-holding window,
    then higher demand, then menu order) and assigns each batch to the station
    that becomes free first. Time zero is now; serving is due at
    ``minutes_until_serving``. The last batch may be smaller than batch_size.
    """
    if kitchen_capacity < 1:
        raise ValueError("kitchen_capacity must be at least 1.")
    if minutes_until_serving < 0:
        raise ValueError("minutes_until_serving cannot be negative.")

    batch_sizes = batch_sizes or {}
    holding_times = holding_times or {}
    dishes = []
    for index, item in enumerate(forecast.to_dict("records")):
        dish = str(item["dish_name"])
        demand = max(0, int(round(item.get("predicted_servings",
                                           item.get("remaining_predicted_demand", 0)))))
        stock = max(0, int(inventory.get(dish, 0)))
        prep = max(0, int(prep_times.get(dish, 20)))
        batch = max(1, int(batch_sizes.get(dish, 20)))
        additional = max(0, demand - stock)
        count = ceil(additional / batch) if additional else 0
        holding = max(1, int(holding_times.get(dish, 90)))
        dishes.append({
            "index": index, "dish_name": dish, "predicted_demand": demand,
            "available_inventory": stock, "additional_to_prepare": additional,
            "batch_size": batch, "batches_required": count,
            "prep_time_per_batch_min": prep, "safe_holding_time_min": holding,
        })

    # More time-sensitive dishes are cooked first; demand breaks ties.
    ordered = sorted(dishes, key=lambda d: (d["safe_holding_time_min"],
                                            -d["additional_to_prepare"], d["index"]))
    station_free = [0] * kitchen_capacity
    scheduled = []
    for dish in ordered:
        batch_count = dish["batches_required"]
        remaining = dish["additional_to_prepare"]
        starts, ends, station_ids, batch_quantities = [], [], [], []
        for _ in range(batch_count):
            station = min(range(kitchen_capacity), key=lambda s: (station_free[s], s))
            start = station_free[station]
            duration = dish["prep_time_per_batch_min"]
            end = start + duration
            quantity = min(dish["batch_size"], remaining)
            remaining -= quantity
            station_free[station] = end
            starts.append(start)
            ends.append(end)
            station_ids.append(station + 1)
            batch_quantities.append(quantity)

        first_start = min(starts) if starts else None
        last_finish = max(ends) if ends else 0
        finish_slack = minutes_until_serving - last_finish
        on_time = (last_finish <= minutes_until_serving) if batch_count else True
        if not batch_count:
            recommendation = "Sufficient stock — stop additional preparation"
        elif not on_time:
            recommendation = (f"Capacity bottleneck: latest batch finishes {last_finish} min "
                              f"from now, {abs(finish_slack)} min after serving")
        elif first_start == 0:
            recommendation = f"Start now — {batch_count} batch(es), finish by T+{last_finish} min"
        else:
            recommendation = f"Scheduled — start at T+{first_start} min, finish by T+{last_finish} min"

        dish.update({
            "estimated_total_prep_min": sum(ends[i] - starts[i] for i in range(len(starts))),
            "scheduled_start_min": first_start,
            "scheduled_finish_min": last_finish if batch_count else 0,
            "finish_slack_min": finish_slack if batch_count else minutes_until_serving,
            "on_time": on_time,
            "batch_quantities": batch_quantities,
            "station_assignments": station_ids,
            "kitchen_capacity": kitchen_capacity,
            "minutes_until_serving": minutes_until_serving,
            "recommendation": recommendation,
        })
        scheduled.append(dish)

    # Keep output in the same order as the menu/forecast.
    scheduled.sort(key=lambda d: d["index"])
    return pd.DataFrame(scheduled).drop(columns=["index"])
