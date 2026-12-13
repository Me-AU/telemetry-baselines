"""Draw the time-aligned holdout chart using standard-library SVG output."""
from datetime import datetime
from signals import SPLIT, STEP


def chart(raw, grid, repeated, rows, data):
    navy, teal, orange, blue = "#152f46", "#007d6f", "#b54a22", "#7359a8"
    shapes = ['''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="812" viewBox="0 0 960 812" role="img" aria-labelledby="title desc">
<title id="title">Timestamp audit and predictions on a synthetic test day</title>
<desc id="desc">The first panel contrasts raw duplicate readings with the retained observations. The second aligns predictions to observation time. Shaded bands mark the effect of gaps. The footer compares two 15-minute forecast errors.</desc>
<rect width="960" height="812" fill="#f6f8fb" rx="16"/>
<g font-family="Segoe UI, Arial, sans-serif" fill="#152f46">''']
    add = shapes.append

    def text(x, y, label, size=15, color=navy, bold=False, anchor="start"):
        add(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{700 if bold else 400}" text-anchor="{anchor}">{label}</text>')

    def x(t):
        return 82 + 8.75 * ((t - SPLIT) / STEP)

    def y(base, kw):
        return base + (90 - kw) * 2.4

    def trace(base, pairs, color, width, dash=""):
        parts = []
        last = None
        for t, kw in pairs:
            command = "L" if last and t == last + STEP else "M"
            parts.append(f"{command}{x(t):.2f} {y(base, kw):.2f}")
            last = t
        add(f'<path d="{" ".join(parts)}" stroke="{color}" fill="none" '
            f'stroke-width="{width}" stroke-linejoin="round" stroke-dasharray="{dash or "none"}"/>')

    def dots(base, pairs, color, radius):
        for t, kw in pairs:
            add(f'<circle cx="{x(t)}" cy="{y(base, kw):.2f}" r="{radius}" fill="{color}"/>')

    def axes(base, span):
        for t, record in grid.items():
            if t >= SPLIT and not record:
                add(f'<rect x="{x(t)-4.375}" y="{base}" width="{span*8.75}" height="192" fill="#fae7d5"/>')
        for kw in (10, 30, 50, 70, 90):
            yp = y(base, kw)
            add(f'<path d="M82 {yp} H922" stroke="#d5e0e6"/>')
            text(65, yp + 5, kw, 14, anchor="end")
        for h in range(0, 24, 3):
            text(82 + 35*h, base+218, f"{h:02}:00", 14, anchor="middle")
        text(922, base+218, "UTC", 14, anchor="end")

    text(36, 35, "SYNTHETIC POWER   /   08 JAN 2026   /   HELD-OUT DAY", 15, teal, True)
    text(36, 81, "When can a prediction be scored?", 34, bold=True)
    text(36, 125, "01   Readings · kW", 21, bold=True)
    text(335, 125, "Retained series", 16, teal, True)
    text(520, 125, "Repeated reading", 16, orange, True)
    text(746, 125, "Shading = gap", 16)
    observations = [(t, r.power_kw) for t, r in grid.items() if t >= SPLIT and r]
    duplicates = [(r.time, r.power_kw) for r in raw if r.time >= SPLIT
                  and r.time in repeated and grid[r.time] != r]
    axes(145, 1)
    trace(145, observations, teal, 2.5)
    dots(145, observations, teal, 1.9)
    dots(145, duplicates, orange, 5)
    text(36, 409, "02   By target time · kW", 21, bold=True)
    text(335, 409, "Observed", 16, navy, True)
    text(468, 409, "Operating baseline", 16, blue, True)
    text(683, 409, "15 min forecast", 16, teal, True)
    axes(430, 3)
    for model, color, dash in [("operating", blue, "5 4"), ("forecast", teal, "")]:
        trace(430, [(datetime.fromisoformat(r["target_utc"]), r["estimate_kw"])
                    for r in rows if r["model"] == model], color, 2.6, dash)
    dots(430, observations, navy, 2.7)
    text(36, 687, "Each missing reading removes three target times from the common comparison.", 17)
    add('<path d="M36 713 H924" stroke="#c9d7df"/>')
    for x0, model, label, color in [(36, "forecast", "Forecast MAE", teal),
                                     (366, "persistence", "Persistence MAE", navy)]:
        text(x0, 746, label, 16, color, True)
        text(x0, 783, f"{data['test_metrics'][model]['mae_kw']:.4f} kW", 26, color, True)
    text(700, 746, "Shared targets", 16, bold=True)
    text(700, 783, f"{data['test_metrics']['forecast']['n']} of 96", 26, bold=True)
    return "\n".join(shapes) + "\n</g>\n</svg>\n"
