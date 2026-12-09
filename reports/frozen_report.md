# Frozen-set report: ets_damped

Baseline: `runrate_ytd`. Criterion: {"ci_lower_bound_above": 0.0, "coverage_tolerance_points": 10.0, "interval_level": 0.8, "min_rel_mape_gain_vs_baseline": 0.1, "origins": [3, 6, 9]}

## Gain vs baseline (relative MAPE reduction, 95% CI)

| origin | gain | CI |
|---|---|---|
| 3 | 25.5% | 14.2 to 35.1 |
| 6 | 13.8% | 0.5 to 27.4 |
| 9 | 29.9% | 6.8 to 46.1 |
| all | 22.5% | 14.5 to 30.8 |

## Interval coverage

| method     |   m |   coverage |   mean_width_pct |   n |
|:-----------|----:|-----------:|-----------------:|----:|
| ets_damped |   3 |       87.3 |             13.1 | 300 |
| ets_damped |   6 |       86.3 |              7.2 | 300 |
| ets_damped |   9 |       82.3 |              2.7 | 300 |

## All methods, frozen set

| method         |   m |   mape |   mape_unknown |   median_ape |   bias |   n |
|:---------------|----:|-------:|---------------:|-------------:|-------:|----:|
| ets_damped     |   3 |   3.13 |           4.4  |         1.25 |   0.35 | 300 |
| ets_damped     |   6 |   2.08 |           4.57 |         0.73 |   0.26 | 300 |
| ets_damped     |   9 |   0.83 |           3.48 |         0.28 |  -0.15 | 300 |
| runrate_l3m    |   3 |   4.2  |           5.97 |         2.02 |   0.52 | 300 |
| runrate_l3m    |   6 |   2.36 |           4.92 |         1.19 |   0.38 | 300 |
| runrate_l3m    |   9 |   1.18 |           4.89 |         0.51 |  -0.42 | 300 |
| runrate_l6m    |   3 |   4.26 |           5.99 |         2.01 |   0.33 | 300 |
| runrate_l6m    |   6 |   2.42 |           5.21 |         1.11 |   0.43 | 300 |
| runrate_l6m    |   9 |   1.2  |           5.04 |         0.53 |  -0.22 | 300 |
| runrate_ytd    |   3 |   4.2  |           5.97 |         2.02 |   0.52 | 300 |
| runrate_ytd    |   6 |   2.42 |           5.21 |         1.11 |   0.43 | 300 |
| runrate_ytd    |   9 |   1.18 |           4.94 |         0.62 |  -0.13 | 300 |
| seasonal_naive |   3 |   4.49 |           6.14 |         2.31 |  -0.4  | 300 |
| seasonal_naive |   6 |   3.08 |           6.42 |         1.48 |  -0.26 | 300 |
| seasonal_naive |   9 |   1.65 |           6.92 |         0.69 |  -0.1  | 300 |
| seasonal_yoy   |   3 |   4.04 |           5.49 |         1.41 |   1    | 300 |
| seasonal_yoy   |   6 |   2.87 |           6.01 |         0.93 |   0.62 | 300 |
| seasonal_yoy   |   9 |   1.46 |           6.49 |         0.46 |   0.28 | 300 |

**Verdict: PASSED** {"gain_ok": {"3": true, "6": true, "9": true}, "coverage_ok": true, "passed": true}
