"""FastAPI inference endpoint for Bhoj."""
from pathlib import Path
import sys
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "ml"))
from scenario import run_scenario

app = FastAPI(title="Bhoj Demand Forecast API", version="0.1.0",
              description="Synthetic-data research/demo API for dish demand forecasting.")

class Dish(BaseModel):
    dish_name: str
    dish_category: str
    dish_popularity: float = Field(ge=0, le=1)
    is_vegetarian: int = Field(ge=0, le=1)
    inventory: int = Field(ge=0)
    prep_time_min: int = Field(default=20, ge=0)
    batch_size: int = Field(default=25, ge=1)
    holding_time_min: int = Field(default=90, ge=1, le=720)

class ForecastRequest(BaseModel):
    guest_count: int = Field(gt=0)
    expected_attendance_rate: float = Field(ge=0.1, le=1)
    event_start_hour: int = Field(ge=0, le=23, default=20)
    meal_type: str = "dinner"
    temperature_c: float = Field(ge=-10, le=45, default=10)
    fog_level: int = Field(ge=0, le=3, default=1)
    baraat_delay_min: int = Field(ge=0, le=240, default=0)
    minutes_until_serving: int = Field(ge=0, le=360, default=60)
    menu: list[Dish]
    kitchen_capacity: int = Field(default=2, ge=1, le=12)

@app.get("/health")
def health():
    return {"status": "ok", "service": "bhoj"}

@app.post("/forecast")
def forecast(req: ForecastRequest):
    if not req.menu:
        raise HTTPException(status_code=400, detail="Menu must contain at least one dish.")
    event = req.model_dump(exclude={"menu", "baraat_delay_min", "minutes_until_serving", "kitchen_capacity"})
    menu, inventory, prep, batches = [], {}, {}, {}
    for dish in req.menu:
        item = dish.model_dump()
        inventory[item["dish_name"]] = item.pop("inventory")
        prep[item["dish_name"]] = item.pop("prep_time_min")
        batches[item["dish_name"]] = item.pop("batch_size")
        item.pop("holding_time_min", None)
        menu.append(item)
    try:
        result = run_scenario(event, menu, req.baraat_delay_min, inventory, prep,
                              batches, req.minutes_until_serving)
        return {"delay_minutes": req.baraat_delay_min,
                "data_note": "Forecasts are based on a synthetic training dataset.",
                "recommendations": result.to_dict(orient="records")}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail="Model not trained yet. Run python ml/train.py first.") from exc

# Dynamic Phase 3 endpoint. Kept separate from /forecast for backwards compatibility.
from typing import Optional
try:
    from dynamic_simulator import simulate_event
except ImportError:
    from ml.dynamic_simulator import simulate_event

class DynamicForecastRequest(ForecastRequest):
    current_time_min: int = Field(default=0, ge=-360, le=720,
                                  description="Minutes relative to planned serving start; negative is before serving.")
    observed_arrivals: Optional[int] = Field(default=None, ge=0)

@app.post("/simulate")
def simulate(req: DynamicForecastRequest):
    if not req.menu:
        raise HTTPException(status_code=400, detail="Menu must contain at least one dish.")
    if req.observed_arrivals is not None and req.observed_arrivals > req.guest_count:
        raise HTTPException(status_code=400, detail="Observed arrivals cannot exceed invited guests.")
    event = req.model_dump(exclude={"menu", "baraat_delay_min", "minutes_until_serving",
                                    "current_time_min", "observed_arrivals", "kitchen_capacity"})
    menu, inventory, prep, batches = [], {}, {}, {}
    for dish in req.menu:
        item = dish.model_dump()
        inventory[item["dish_name"]] = item.pop("inventory")
        prep[item["dish_name"]] = item.pop("prep_time_min")
        batches[item["dish_name"]] = item.pop("batch_size")
        item.pop("holding_time_min", None)
        menu.append(item)
    try:
        forecast, recommendations, details = simulate_event(
            event, menu, req.baraat_delay_min, req.current_time_min,
            inventory, prep, batches, req.observed_arrivals,
            kitchen_capacity=req.kitchen_capacity,
            holding_times={d.dish_name: d.holding_time_min for d in req.menu})
        return {
            "summary": details["summary"],
            "dish_forecasts": forecast.to_dict(orient="records"),
            "recommendations": recommendations.to_dict(orient="records"),
            "arrival_timeline": details["timeline"].to_dict(orient="records"),
            "kitchen_capacity": req.kitchen_capacity,
            "schedule_note": "Batch timing is a simulated shared-station schedule, not a validated kitchen execution plan.",
        }
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Simulation failed: {exc}") from exc
