"""Precompute the monthly forecast paths used by docs/demo.html (frozen series only).

Each series is indexed so that the 12 months before the target year average 100."""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runrate.backtest import seasonal_strength  # noqa: E402
from runrate.methods import METHODS  # noqa: E402
from runrate.metrics import rel_gain, summarize  # noqa: E402

SHOWN = ["runrate_ytd", "runrate_l3m", "seasonal_naive", "seasonal_yoy", "ets_damped"]


def one(args):
    sid, cat, y = args
    s = len(y) - 12  # last full year of the series is the target year
    scale = y[s - 12 : s].mean() / 100
    fs, _ = seasonal_strength(y[: len(y) - 24])
    paths = {}
    for m in range(1, 12):
        hist = y[: s + m]
        paths[m] = {k: [round(float(v) / scale, 1) for v in METHODS[k](hist, m)] for k in SHOWN}
    return {
        "id": sid, "category": cat, "seasonality": round(fs, 2),
        "past": [round(float(v) / scale, 1) for v in y[s - 24 : s]],
        "year": [round(float(v) / scale, 1) for v in y[s : s + 12]],
        "paths": paths,
    }


def scoreboard():
    """Frozen-set numbers shown on the demo's scoreboard tab."""
    fro = pd.read_csv("reports/backtest_frozen.csv")
    s = summarize(fro)
    by = {k: {int(r.m): {"mape": r.mape, "mape_unknown": r.mape_unknown} for r in d.itertuples()} for k, d in s.groupby("method")}
    gains = {str(m or "all"): [round(100 * x, 1) for x in rel_gain(fro, "ets_damped", m=m)] for m in (3, 6, 9, None)}
    return {"by_method": by, "gain_ets_vs_runrate": gains, "n_series": int(fro.M4id.nunique())}


if __name__ == "__main__":
    sample = pd.read_csv("data/sample_ids.csv")
    fro = sample[sample.split == "frozen"]
    z = np.load("data/cache/series.npz")
    jobs = [(r.M4id, r.category, z[r.M4id]) for r in fro.itertuples()]
    with Pool(2) as p:
        out = p.map(one, jobs, chunksize=4)
    out.sort(key=lambda d: (d["category"], -d["seasonality"]))
    Path("docs/demo_data.json").write_text(json.dumps({"series": out, "scoreboard": scoreboard()}, separators=(",", ":")))
    print(len(out), "series,", Path("docs/demo_data.json").stat().st_size // 1024, "KB")
