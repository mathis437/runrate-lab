"""Metrics, paired bootstrap and conformal intervals for landing forecasts."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .methods import BASELINE


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["method", "m"])
    out = g.agg(mape=("ape", "mean"), mape_unknown=("ape_unknown", "mean"), median_ape=("ape", "median"), bias=("pe", "mean"), n=("ape", "size"))
    out[["mape", "mape_unknown", "median_ape", "bias"]] *= 100
    return out.reset_index().round(2)


def _cluster_means(df, method, m):
    d = df[df.method == method]
    if m is not None:
        d = d[d.m == m]
    return d.groupby("M4id").ape.agg(["sum", "count"])


def rel_gain(df, method, baseline=BASELINE, m=None, n_boot=4000, seed=0):
    """Relative reduction of mean APE versus the baseline, with a bootstrap CI.

    Series are resampled as whole clusters (their blocks and origins stay together)."""
    a, b = _cluster_means(df, method, m), _cluster_means(df, baseline, m)
    idx = a.index.intersection(b.index)
    a, b = a.loc[idx], b.loc[idx]
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, len(idx), size=(n_boot, len(idx)))
    ga = a["sum"].to_numpy()[pick].sum(1) / a["count"].to_numpy()[pick].sum(1)
    gb = b["sum"].to_numpy()[pick].sum(1) / b["count"].to_numpy()[pick].sum(1)
    boot = 1 - ga / gb
    point = 1 - a["sum"].sum() / a["count"].sum() / (b["sum"].sum() / b["count"].sum())
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return float(point), float(lo), float(hi)


def conformal_calibrate(df: pd.DataFrame, level: float = 0.8) -> dict:
    """Quantiles of log(actual/forecast) per (method, origin), from a calibration set."""
    q = {}
    a = (1 - level) / 2
    for (method, m), d in df.groupby(["method", "m"]):
        lo, hi = np.quantile(d.log_ratio, [a, 1 - a])
        q[f"{method}|{m}"] = [float(lo), float(hi)]
    return q


def coverage(df: pd.DataFrame, q: dict) -> pd.DataFrame:
    rows = []
    for (method, m), d in df.groupby(["method", "m"]):
        lo, hi = q[f"{method}|{m}"]
        inside = (d.log_ratio >= lo) & (d.log_ratio <= hi)
        width = (np.exp(hi) - np.exp(lo)) * d.forecast / d.actual
        rows.append((method, m, 100 * inside.mean(), 100 * width.mean(), len(d)))
    return pd.DataFrame(rows, columns=["method", "m", "coverage", "mean_width_pct", "n"]).round(1)


def by_strength(df: pd.DataFrame, bins=(0, 0.3, 0.6, 1.01)) -> pd.DataFrame:
    labels = [f"{lo:.1f}-{min(hi, 1):.1f}" for lo, hi in zip(bins[:-1], bins[1:])]
    d = df.assign(strength_band=pd.cut(df.seasonal_strength, bins=list(bins), labels=labels, right=False))
    out = d.groupby(["strength_band", "method"], observed=True).agg(mape=("ape", "mean"), series=("M4id", "nunique"))
    out["mape"] = (out.mape * 100).round(2)
    return out.reset_index()
