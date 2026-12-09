# Design decisions

| Decision | Why |
| --- | --- |
| Target is the **full-year total**, forecast from months 3, 6 and 9 | It is the question finance and partnership teams ask all year ("where will we land?"), and it is what a run rate is used for. |
| Two metrics: error on the year total **and** error on the unknown part | The year-total error shrinks late in the year for every method because more of it is already known. The unknown-part error shows whether the *forecast* improved. |
| Last two complete years of each series as targets, three origins each | Gives 6 landings per series without any look-ahead. The 6 are correlated, so intervals resample whole series (cluster bootstrap). |
| Split by series, not by time | The frozen series are never seen while choosing anything. A time split would leak series-level information such as seasonality. |
| Candidate set fixed before tuning (6 methods) | Avoids hunting for a winner among many variants. Tuning only chooses among these. |
| Pre-registered bar: gain of at least 10% at **every** origin, 95% CI lower bound above 0, and 80% intervals within 10 points of nominal coverage | A pass needs the uncertainty to clear the bar too, not just the point estimate. Written in `frozen/lock.json` before the frozen set is scored. |
| Intervals by split-conformal calibration on the tuning set | Distribution-free, simple, and checked on data that was not used to calibrate. |
| Frozen set scored once, with an access log; code hash and id fingerprints locked | Same discipline as [llm-eval-protocol](https://github.com/mathis437/llm-eval-protocol). |
| Seasonal-strength split of the results is labelled exploratory | It was decided after seeing the data, on all 300 series pooled. It suggests a mechanism, it does not prove one. |

## Not done, on purpose

- No calendar effects (holidays, working days) and no one-off events: M4 dates are synthetic.
- No machine-learning models: the point is the comparison with a run rate and the measurement discipline, not leaderboard chasing.
- No tuning of Holt-Winters hyperparameters beyond the library's own fit.
