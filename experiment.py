"""Reproduce the synthetic 15-minute power experiment with Python 3.10+."""
import argparse
import csv
import json
from pathlib import Path

from chart import chart
from evaluation import run
from signals import SEED, clean, source


def table(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def reading(t, row):
    return dict(timestamp_utc=t.isoformat(), load_pct=row.load_pct if row else None,
                power_kw=row.power_kw if row else None)


def export(out):
    out.mkdir(exist_ok=True, parents=True)
    raw = list(source())
    grid, repeated = clean(raw)
    rows, metrics = run(grid)
    data = {"synthetic": True, "seed": SEED, "raw_rows": len(raw),
            "duplicate_rows": len(repeated), "grid_slots": len(grid),
            "missing_slots": sum(x is None for x in grid.values()), **metrics}
    table(out / "raw.csv", [reading(r.time, r) for r in raw])
    table(out / "clean.csv", [reading(t, x) for t, x in grid.items()])
    table(out / "estimates.csv", rows)
    report = json.dumps(data, indent=2) + "\n"
    (out / "metrics.json").write_text(report, encoding="utf-8", newline="\n")
    (out / "holdout.svg").write_text(chart(raw, grid, repeated, rows, data), encoding="utf-8", newline="\n")
    print(report, end="")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("results"))
    export(parser.parse_args().out)
