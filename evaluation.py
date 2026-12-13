"""Fit two lines and audit the time attached to each prediction."""
from dataclasses import dataclass
from datetime import datetime
from statistics import fmean, linear_regression

from signals import STEP, SPLIT


@dataclass(frozen=True)
class Estimate:
    model: str
    origin: datetime
    target: datetime
    sources: tuple[datetime, ...]
    value: float


HORIZONS = {"operating": 0, "forecast": 1, "persistence": 1}


def windows(grid):
    for t, current in grid.items():
        prev, older = grid.get(t - STEP), grid.get(t - 2 * STEP)
        if current and prev and older:
            yield older, prev, current


def fit(grid):
    training = [(a, b, c) for a, b, c in windows(grid) if c.time < SPLIT]
    same_time = linear_regression([c.load_pct for a, b, c in training],
                                  [c.power_kw for a, b, c in training])
    # Use only the change in load already visible at the forecast origin.
    ahead = linear_regression([b.load_pct - a.load_pct for a, b, c in training],
                              [c.power_kw - b.power_kw for a, b, c in training])
    return same_time, ahead, len(training)


def predict(older, prev, current, models):
    operating, ahead, _ = models
    delta = ahead.intercept + ahead.slope * (prev.load_pct - older.load_pct)
    return (
        Estimate("operating", current.time, current.time, (current.time,),
                 operating.intercept + operating.slope * current.load_pct),
        Estimate("forecast", prev.time, prev.time + STEP, (older.time, prev.time),
                 prev.power_kw + delta),
        Estimate("persistence", prev.time, prev.time + STEP, (prev.time,), prev.power_kw)
    )


def evaluate(estimate, grid):
    """Validate the observation and feature times before calculating a signed residual."""
    if estimate.target != estimate.origin + HORIZONS[estimate.model] * STEP:
        raise ValueError("Incorrect target shift")
    if not grid.get(estimate.target):
        raise ValueError("Missing target")
    if any(t > estimate.origin for t in estimate.sources):
        raise ValueError("Future leakage")
    if any(not grid.get(t) for t in estimate.sources):
        raise ValueError("Missing input reading")
    return grid[estimate.target].power_kw - estimate.value


def errors(values):
    return {"mae_kw": round(fmean(abs(e) for e in values), 4),
            "rmse_kw": round(fmean(e * e for e in values) ** .5, 4)}


def run(grid):
    models = fit(grid)
    residuals = {name: [] for name in HORIZONS}
    rows = []
    for older, prev, current in windows(grid):
        if current.time < SPLIT:
            continue
        for est in predict(older, prev, current, models):
            residual = evaluate(est, grid)
            residuals[est.model].append(residual)
            rows.append({"model": est.model, "origin_utc": est.origin.isoformat(),
                         "target_utc": est.target.isoformat(),
                         "observation_kw": current.power_kw, "estimate_kw": round(est.value, 6),
                         "observed_minus_estimate_kw": round(residual, 6)})
    metrics = {model: {"horizon_minutes": HORIZONS[model] * 15, "n": len(values),
                       **errors(values)} for model, values in residuals.items()}
    return rows, {"training_targets": models[2], "test_start_utc": SPLIT.isoformat(),
                  "test_metrics": metrics}
