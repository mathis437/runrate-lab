"""Full-year landing methods.

Every method answers the same question, the one a partnership or finance team
asks all year long: *we are `m` months into a 12-month year, what will the year
total be?*  A method receives the monthly history up to the forecast origin (the
last `m` points are the year-to-date actuals) and returns the forecast of the
`12 - m` remaining months.  The landing is year-to-date actuals plus that forecast.
"""
from __future__ import annotations

import warnings

import numpy as np

HORIZON_YEAR = 12


def _split(history: np.ndarray, m: int):
    ytd = history[-m:]
    return ytd, history[: len(history) - m]


def _prior_year(history: np.ndarray, m: int) -> np.ndarray:
    """Same 12 months, one year earlier, aligned with the current year."""
    s = len(history) - m
    return history[s - 12 : s]


def runrate_ytd(history, m):
    """Classic run rate: average month so far, held flat."""
    ytd, _ = _split(history, m)
    return np.full(HORIZON_YEAR - m, ytd.mean())


def runrate_l3m(history, m):
    """Recent run rate: average of the last 3 months, held flat."""
    return np.full(HORIZON_YEAR - m, history[-3:].mean())


def runrate_l6m(history, m):
    """Recent run rate: average of the last 6 months, held flat."""
    return np.full(HORIZON_YEAR - m, history[-6:].mean())


def seasonal_naive(history, m):
    """Remaining months repeat the same months of last year."""
    return _prior_year(history, m)[m:].copy()


def seasonal_yoy(history, m):
    """Last year's remaining months, scaled by this year's YTD growth.

    The 'seasonal run rate': keeps the shape of the year, adopts the pace."""
    ytd, _ = _split(history, m)
    prev = _prior_year(history, m)
    growth = ytd.sum() / prev[:m].sum()
    return prev[m:] * growth


def ets_damped(history, m, max_history: int = 132):
    """Holt-Winters (damped additive trend, additive seasonality) on the log scale."""
    from statsmodels.tsa.holtwinters import ExponentialSmoothing

    y = np.log(np.asarray(history[-max_history:], float))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fit = ExponentialSmoothing(
            y,
            trend="add",
            damped_trend=True,
            seasonal="add",
            seasonal_periods=12,
            initialization_method="estimated",
        ).fit()
        fc = fit.forecast(HORIZON_YEAR - m)
    return np.exp(fc)


METHODS = {
    "runrate_ytd": runrate_ytd,
    "runrate_l3m": runrate_l3m,
    "runrate_l6m": runrate_l6m,
    "seasonal_naive": seasonal_naive,
    "seasonal_yoy": seasonal_yoy,
    "ets_damped": ets_damped,
}

BASELINE = "runrate_ytd"


def landing(method: str, history, m: int) -> float:
    """Forecast of the full-year total made after `m` months of the year."""
    history = np.asarray(history, float)
    ytd = history[-m:].sum()
    return float(ytd + METHODS[method](history, m).sum())
