"""A four-day, entirely fictional power trace and a causal cleaning policy."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import math
import random


START = datetime(2026, 1, 5, tzinfo=timezone.utc)
STEP = timedelta(minutes=15)
SPLIT = START + timedelta(days=3)
SLOTS = 384
SEED = 731
MISSING = {14, 77, 133, 177, 240, 306, 330, 351}
REPEATED = {28, 120, 244, 298, 322, 358, 380}


@dataclass(frozen=True)
class Reading:
    time: datetime
    load_pct: float
    power_kw: float


def source(seed=SEED):
    """Simulate an electrical load and its slower power response."""
    rng = random.Random(seed)
    power = 56.0
    for n in range(SLOTS):
        phase = 2 * math.pi * n / 96
        load = 52 + 25 * math.sin(phase) + 9 * math.cos(4 * phase) + rng.uniform(-2, 2)
        power = .60 * power + .40 * (8 + .82 * load) + rng.uniform(-1.3, 1.3)
        if n in MISSING:
            continue
        time = START + n * STEP
        yield Reading(time, round(load, 3), round(power, 3))
        if n in REPEATED:
            # Deliberately conflicting second copy. Arrival order is known here.
            yield Reading(time, round(load, 3), round(power + 8, 3))


def clean(rows):
    """Keep the first arrival. Mark missing timestamps without interpolating them."""
    observed = {}
    repeated = []
    for row in rows:
        interval, remainder = divmod(row.time - START, STEP)
        if remainder or interval not in range(SLOTS):
            raise ValueError("A timestamp is off grid or outside the experiment")
        if row.time in observed:
            repeated.append(row.time)
        else:
            observed[row.time] = row
    grid = {START + i * STEP: observed.get(START + i * STEP) for i in range(SLOTS)}
    return grid, repeated
