"""Combine historical sales, demand forecasts and inventory planning."""
from math import ceil

from .data import WEEKS, week_date
from .forecast import BUFFER, HOLDOUT, evaluate, fit, mae, predict

HISTORY = 12
HORIZONS = (4, 8, 12)


def prepare(groups):
    series = {}
    for key, rows in groups.items():
        demand = [row["ordered"] for row in rows]
        series[key] = {
            "rows": rows,
            "coefficients": fit(demand),
            "evaluation": evaluate(demand),
        }
    return series


def summarize(series, sku, warehouse, horizon, uplift):
    groups = [group for (product, location), group in series.items()
              if sku in ("all", product) and warehouse in ("all", location)]
    history = []
    for index in range(WEEKS - HISTORY, WEEKS):
        rows = [group["rows"][index] for group in groups]
        history.append({
            "week": week_date(index),
            **{field: sum(row[field] for row in rows) for field in ("ordered", "fulfilled", "revenue")},
        })

    forecast = [0] * horizon
    plan = []
    for group in groups:
        row = group["rows"][-1]
        projected = [round(predict(group["coefficients"], WEEKS + index) * (1 + uplift / 100))
                     for index in range(max(horizon, row["lead_weeks"]))]
        forecast = [total + units for total, units in zip(forecast, projected)]
        lead_demand = sum(projected[:row["lead_weeks"]])
        target = ceil(lead_demand * (1 + BUFFER))
        plan.append({field: row[field] for field in ("sku", "product", "warehouse", "lead_weeks", "on_hand")}
                    | {"lead_demand": lead_demand, "target": target,
                       "reorder": max(0, target - row["on_hand"])})

    def aggregate_holdout(field):
        return [sum(group["evaluation"][field][index] for group in groups) for index in range(HOLDOUT)]

    ordered = sum(row["ordered"] for row in history)
    fulfilled = sum(row["fulfilled"] for row in history)
    actual = aggregate_holdout("actual")
    return {
        "history": history,
        "forecast": [{"week": week_date(WEEKS + idx), "units": units} for idx, units in enumerate(forecast)],
        "kpis": {"revenue": sum(row["revenue"] for row in history), "fulfilled": fulfilled,
                 "fill_rate": fulfilled / ordered if ordered else 0, "forecast_units": sum(forecast)},
        "validation": {"model_mae": round(mae(actual, aggregate_holdout("model")), 1),
                       "baseline_mae": round(mae(actual, aggregate_holdout("baseline")), 1),
                       "start": week_date(WEEKS - HOLDOUT), "end": week_date(WEEKS - 1)},
        "inventory": sorted(plan, key=lambda row: -row["reorder"]),
    }
