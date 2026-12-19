# Solar power analytics · Modeling healthy output from plant telemetry

<a name="industrial-telemetry--operating-baselines-and-forecasting"></a>

<a name="telemetry-baselines"></a>

Cloud cover and a struggling inverter can produce similar drops in solar power. I built a [behavioral digital twin](https://github.com/Me-AU/engineering-case-studies/blob/main/cases/industrial-signal-modeling.md) to estimate what a healthy plant would produce under the same weather conditions. Operators could use a persistent gap to decide where to investigate. A gap alone cannot identify a fault.

Weeks of poor output can teach a model to expect too little power. I screened the SCADA feeds for sensor problems, selected healthy operating periods and compared five models. Irradiance in the plane of the panels was the strongest input. A **random forest** had the lowest mean absolute percentage error and remained competitive on mean absolute error.

The separate experiment below uses generated readings to show why an operating reference and a forecast need different inputs. An operator explaining power output now can see data a forecaster lacked 15 minutes ago.

**[Read the model selection story](https://me-au.github.io/engineering-case-studies/story-solar.html)** · [Follow the data preparation](https://github.com/Me-AU/engineering-case-studies/blob/main/cases/industrial-telemetry.md) · [Explore the simulated day](https://me-au.github.io/engineering-case-studies/solar.html)

[![Python tests](https://github.com/Me-AU/telemetry-baselines/actions/workflows/tests.yml/badge.svg)](https://github.com/Me-AU/telemetry-baselines/actions/workflows/tests.yml)

## A separate forecasting experiment

A forecast issued at 23:45 belongs beside the reading at midnight. An operating baseline at midnight can already use the load measured at midnight. Plotting the two at their issue times would compare different observations.

I built this Python experiment to trace that choice from [timestamp cleanup](https://github.com/Me-AU/engineering-case-studies/blob/main/cases/industrial-telemetry.md) to the final score. It generates four days of **fictional electrical load and power** with deliberate timing defects. Two linear models and a persistence forecast share 87 evaluation timestamps. All results below come from this simulation.

![Held-out synthetic day showing raw repeated readings, gaps, the cleaned series, operating baseline and 15-minute forecast aligned to observation time.](results/holdout.svg)

## Reproduce the result

Use Python 3.10 or later. No downloads, credentials or third-party packages are required. Run from the repository root.

```sh
python experiment.py
python -m unittest -v
```

The first command regenerates the [raw readings](results/raw.csv), [clean grid](results/clean.csv), [predictions and residuals](results/estimates.csv), [metrics](results/metrics.json) and [chart](results/holdout.svg) in `results/`. Add `--out my-run` to preserve the checked-in reference output.

## What the numbers show

All three methods were scored on the same **87 held-out timestamps**. Errors are in kilowatts.

- **15-minute forecast** — MAE 1.1347, RMSE 1.4350.
- **15-minute persistence** — MAE 1.6043, RMSE 1.9235.
- **Same-time operating baseline** — MAE 2.0722, RMSE 2.5862.

The forecast has lower mean absolute error than persistence on this generated day. The synthetic power response lags changing load, which gives recent load movement predictive value. The operating baseline has a different task and cannot be ranked as another 15-minute forecast. These numbers describe a single simulation and provide no estimate of real equipment performance.

### Reconcile the timestamps

[The generator](signals.py) uses seed 731 and a 15-minute UTC grid beginning 5 January 2026. Load is expressed as a percentage and power in kW. It produces 383 rows. Keeping the first arrival at each timestamp discards seven repeated readings. The 376 remaining measurements occupy a 384-slot grid with eight gaps. Missing values stay blank.

[The evaluator](evaluation.py) fits two ordinary least-squares lines on 271 complete training windows with targets before 8 January. Each scored window contains the target reading and the preceding two readings. Three isolated gaps in the final day rule out nine of its 96 target times. The 04:30 gap, for example, excludes 04:30, 04:45 and 05:00. The first eligible window after that ends at 05:15.

### Fit and score

- **Operating baseline.** Estimate current power from current load. This is a same-time reference for checking how the equipment is operating.
- **Forecast.** Fit the change in power over the next interval against the change in load over the last interval. Add the estimated change to the latest observed power. Only information available at the forecast origin enters the features.
- **Persistence.** Use the last observed power as the next prediction. This is the simplest reference for the 15-minute forecast.

At midnight on the test day, measured power was 56.251 kW. The operating baseline gave 57.635 kW. The forecast issued 15 minutes earlier gave 53.801 kW. Their signed residuals (observed minus estimated) were approximately −1.384 and +2.450 kW. The first three rows of [estimates.csv](results/estimates.csv) show both and the persistence reference.

Tests check timestamp alignment, missing observations, altered future values, duplicate handling, a deliberately shifted prediction and a hand-calculated pair of errors. A retrospective scorer knows whether a target is missing. The forecast itself never receives that target's power or load as a feature.

[Telemetry preparation case](https://github.com/Me-AU/engineering-case-studies/blob/main/cases/industrial-telemetry.md) · [Baseline and forecasting case](https://github.com/Me-AU/engineering-case-studies/blob/main/cases/industrial-signal-modeling.md)
