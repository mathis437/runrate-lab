"""Rolling-origin backtest of full-year landings.

For each series we take its last two complete 12-month blocks as target years.
Inside each, we stand at month 3, 6 and 9, forecast the year total using only
what was known at that point, and compare with what really happened."""
from __future__ import annotations

from multiprocessing import Pool

import numpy as np
import pandas as pd

from .methods import METHODS, landing

ORIGINS = (3, 6, 9)
BLOCKS = (1, 2)  # 1 = last full year of the series, 2 = the year before


def seasonal_strength(y: np.ndarray) -> tuple[float, float]:
    """STL-based seasonal and trend strength (Wang, Smith, Hyndman 2006), in [0, 1]."""
    from statsmodels.tsa.seasonal import STL

    z = np.log(y[-120:])
    res = STL(z, period=12, robust=True).fit()
    fs = max(0.0, 1 - np.var(res.resid) / np.var(res.seasonal + res.resid))
    ft = max(0.0, 1 - np.var(res.resid) / np.var(res.trend + res.resid))
    return float(fs), float(ft)


def _one_series(args):
    sid, category, y, methods = args
    fs, ft = seasonal_strength(y[: len(y) - 12 * max(BLOCKS)])
    rows = []
    for k in BLOCKS:
        s = len(y) - 12 * k
        actual = float(y[s : s + 12].sum())
        for m in ORIGINS:
            hist = y[: s + m]
            for name in methods:
                f = landing(name, hist, m)
                rows.append((sid, category, k, m, name, f, actual, float(hist[-m:].sum()), fs, ft))
    return rows


def backtest(series: dict[str, np.ndarray], categories: dict[str, str], methods=None, processes: int = 2) -> pd.DataFrame:
    methods = list(methods or METHODS)
    jobs = [(sid, categories[sid], y, methods) for sid, y in sorted(series.items())]
    with Pool(processes) as pool:
        out = pool.map(_one_series, jobs, chunksize=4)
    df = pd.DataFrame(
        [r for rows in out for r in rows],
        columns=["M4id", "category", "block", "m", "method", "forecast", "actual", "ytd", "seasonal_strength", "trend_strength"],
    )
    df["pe"] = (df.forecast - df.actual) / df.actual
    df["ape"] = df.pe.abs()
    # error measured on the part of the year that was still unknown at the origin
    df["ape_unknown"] = (df.forecast - df.actual).abs() / (df.actual - df.ytd)
    df["log_ratio"] = np.log(df.actual / df.forecast)
    return df
