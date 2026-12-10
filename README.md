# runrate-lab

**How good is a run rate, and when should you stop trusting it?**

[![CI](https://github.com/mathis437/runrate-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/mathis437/runrate-lab/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.10%20%7C%203.12-blue)
![data](https://img.shields.io/badge/data-M4%20monthly%20(public)-lightgrey)

You are a few months into the year and someone asks where the year will land. The reflex answer is the **run rate**: the average month so far, times twelve. This repo measures that reflex against better methods on **300 real monthly series**, with the same discipline as [llm-eval-protocol](https://github.com/mathis437/llm-eval-protocol): choose on one half, lock the method and the pass bar, score the other half once.

<p align="center"><img src="docs/demo.png" alt="Interactive explorer: one series, the run rate and Holt-Winters forecasts against what happened" width="620"></p>

**[Open the live explorer](https://mathis437.github.io/runrate-lab/demo.html)**

## In 30 seconds

- **A seasonal model beats the run rate by 22.5%** (95% CI 14.5 to 30.8) in error on the full-year total. That is on 150 series never used to choose anything, and it cleared the bar I wrote down before scoring.
- **A run rate looks accurate late in the year for the wrong reason.** At month 9 its error on the year total is only 1.2%, because three quarters of the year is already known. On the months still to come, its error barely moves: 6.0% at month 3, 4.9% at month 9.
- **Seasonality is where it hurts.** On strongly seasonal series a flat run rate has about twice the error of Holt-Winters. On weakly seasonal ones the gap is smaller (exploratory split, see below).
- **It is not a clean sweep, and the repo says so.** At month 6 the gain's confidence interval starts at 0.5%. And in 35% of individual cases the plain run rate beat Holt-Winters.

## Explore it

`docs/demo.html` is a single-page explorer: pick a series, move the "months elapsed" slider, and watch each method's forecast for the rest of the year against what really happened. A Scoreboard tab shows all methods on the held-out set.

```bash
python -m http.server -d docs     # then open http://localhost:8000/demo.html (or use the live link above)
```

## The setup

| | |
| --- | --- |
| **Question** | After `m` months of a year, what will the 12-month total be? |
| **Data** | 300 monthly series from the M4 competition (5 domains, 60 each, 10+ years of history). See `DATA_NOTICE.md`. |
| **Split** | 150 tuning / 150 frozen, stratified by domain, seed 42, sha256 fingerprints of the ids. |
| **Targets** | The last two complete years of each series. Forecast made after month 3, 6 and 9, using only data up to that point. 900 landings per method on the frozen set. |
| **Methods** | Run rate (average month so far) · run rate on the last 3 / 6 months · same months as last year · last year's shape x this year's growth · Holt-Winters with damped trend (log scale). |
| **Locked before scoring** | Chosen method, baseline (run rate), the pass bar, a hash of `methods.py`, and interval calibration. Written to `frozen/lock.json`. |
| **Pass bar** | Gain of at least 10% over the run rate **at every origin**, with the lower end of the 95% CI above 0, and 80% intervals landing within 10 points of 80% coverage. |

<p align="center"><img src="docs/error_by_origin.png" alt="Error by months elapsed, on the year total and on the unknown part" width="900"></p>

## Results on the frozen set

| Mean absolute % error | Origin: month 3 | month 6 | month 9 |
| --- | --- | --- | --- |
| Run rate (average month so far) | 4.20 | 2.42 | 1.18 |
| Last year's shape x YTD growth | 4.04 | 2.87 | 1.46 |
| Holt-Winters (damped) | **3.13** | **2.08** | **0.83** |
| *same, on the part of the year still unknown:* run rate | 5.97 | 5.21 | 4.94 |
| *same:* Holt-Winters | **4.40** | **4.57** | **3.48** |

<p align="center"><img src="docs/frozen_gain.png" alt="Gain of Holt-Winters vs run rate with confidence intervals, against the 10% bar" width="780"></p>

1. **Passed, with a thin spot.** Gains are 25.5%, 13.8% and 29.9% at months 3, 6 and 9, all above the 10% bar. The month-6 interval (0.5 to 27.4) barely clears zero. With 150 series, that origin cannot settle the question alone.
2. **The tuning set told the same story**, which is the reassuring part: 23.5% gain (CI 14.6 to 32.2) there. The three run-rate variants (YTD, last 3 months, last 6 months) are indistinguishable from one another (gain of the 3-month version: 2.1%, CI -1.8 to 5.6). Last year's shape alone (no growth adjustment) was clearly worse than the run rate.
3. **The intervals are honest but a bit wide.** I calibrated 80% intervals on the tuning set. On the frozen set they covered 87%, 86% and 82% of outcomes. The frozen set happened to be easier (Holt-Winters error at month 3 was 3.1% there vs 4.1% on tuning), so a tuning-based calibration over-covers. I report it rather than re-calibrating after the fact. Interval widths are about 13%, 7% and 3% of the year total at months 3, 6 and 9.

### Where the run rate suffers (exploratory)

<p align="center"><img src="docs/seasonality.png" alt="Error by seasonal strength band for three methods" width="780"></p>

Splitting by each series' STL seasonal strength was my idea after seeing the data, on all 300 series pooled, so it suggests a mechanism and proves nothing. It reads as follows: Holt-Winters' gain over the run rate is about 50% on strongly seasonal series (CI 37 to 61), 16% on weakly seasonal ones (CI 9 to 23), and not distinguishable from zero in between (12%, CI -1 to 25).

## What I would take from it

- **Quote a range, not a point.** A run rate is a one-line forecast; the intervals above show how wide the honest range is at month 3.
- **Do not grade a run rate on the full-year total in Q4.** Grade it on the months that were still unknown.
- **The more regular the yearly shape, the less a flat run rate deserves your trust.** When the shape is weak, it is a defensible default, but in this sample it was still beaten.

## Limits

- **M4 is not revenue from a business.** It mixes domains (macro, finance, industry, micro, demographic). It is a fair public stand-in for "many different monthly series", not for any one company's data.
- **No calendar effects, no one-off events** (promotions, contract changes, a partner leaving). Those are where real run rates fail hardest, and M4's synthetic dates cannot represent them.
- **One model family.** Holt-Winters stands for "a seasonal model"; other families might do better or worse. The claim is about run rate vs seasonal modelling, not about this particular model.
- **Six landings per series are correlated.** Intervals resample whole series, but 150 series is still a modest sample.
- **Three origins only** (months 3, 6, 9), and the target years are each series' last two years.

## Reproduce

```bash
git clone https://github.com/mathis437/runrate-lab && cd runrate-lab
pip install -r requirements.txt
python -m pytest -q                      # 15 tests, a few seconds, no data needed
python -m runrate fetch                  # downloads M4 monthly (92 MB), verifies its sha256, caches the 300 series
python -m runrate backtest --split tuning && python -m runrate tune
python -m runrate evaluate-frozen        # refused: already scored once (see frozen/access_log.jsonl)
python scripts/make_figures.py           # rebuilds docs/*.png
```

The committed `frozen/` folder holds the lock and the access log of the real run. To replay the whole protocol from scratch, delete `frozen/` and `reports/`, then run `backtest` for both splits, `freeze --method ets_damped --min-gain 0.10` and `evaluate-frozen`.

## Repo map

| Path | What it is |
| --- | --- |
| `runrate/methods.py` | The six landing methods. Its hash is locked at freeze time. |
| `runrate/backtest.py` | Rolling-origin backtest, no look-ahead (tested). |
| `runrate/metrics.py` | MAPE on total and unknown part, cluster bootstrap, conformal intervals. |
| `runrate/protocol.py` | Freeze, score once, refuse repeats and changes. |
| `frozen/` | `lock.json` (written before scoring) and `access_log.jsonl`. |
| `reports/` | Backtest outputs and `frozen_report.md`. |
| `docs/` | Figures, the explorer (`demo.html`), design decisions. |
| `tests/` | 15 tests: methods on known series, no look-ahead, split determinism, bootstrap, intervals, protocol refusals. |

## Why I built it

I work on a monthly forecasting workflow, and the run rate is the baseline everyone reaches for first. I wanted to know, with numbers I could defend, when it is good enough and when it is not, and I wanted the answer to come from data that anyone can download.
