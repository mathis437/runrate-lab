import numpy as np
import pandas as pd
import pytest

from runrate import data, protocol
from runrate.backtest import ORIGINS, _one_series
from runrate.methods import METHODS, landing
from runrate.metrics import conformal_calibrate, coverage, rel_gain

FAST = [m for m in METHODS if m != "ets_damped"]


def _seasonal(n=120, level=100.0, amp=0.3, growth=0.0):
    t = np.arange(n)
    return level * (1 + amp * np.sin(2 * np.pi * t / 12)) * np.exp(growth * t)


def test_flat_series_every_method_is_exact():
    y = np.full(96, 50.0)
    for name in METHODS:
        assert landing(name, y[:-9], 3) == pytest.approx(600.0, rel=1e-3), name


def test_seasonal_methods_are_exact_on_pure_seasonality():
    y = _seasonal(120)
    actual = y[-12:].sum()
    for m in (3, 6, 9):
        hist = y[: len(y) - 12 + m]
        assert landing("seasonal_naive", hist, m) == pytest.approx(actual)
        assert landing("seasonal_yoy", hist, m) == pytest.approx(actual)


def test_run_rate_is_biased_when_year_starts_low():
    # sine peaks around month 3, so the YTD average at month 3 overstates the rest
    y = _seasonal(120, amp=0.4)
    hist = y[: len(y) - 12 + 3]
    assert landing("runrate_ytd", hist, 3) > y[-12:].sum()


def test_landing_equals_ytd_plus_forecast():
    y = _seasonal(120, growth=0.002)
    hist = y[:-6]
    for name in FAST:
        assert landing(name, hist, 6) == pytest.approx(hist[-6:].sum() + METHODS[name](hist, 6).sum())


def test_backtest_has_no_look_ahead():
    y = _seasonal(130, growth=0.001)
    z = y.copy()
    s = len(y) - 12  # target block 1 starts here
    z[s + 3 :] *= 5.0  # change everything after the month-3 origin
    a = pd.DataFrame(_one_series(("A", "Micro", y, FAST)), columns=range(10))
    b = pd.DataFrame(_one_series(("A", "Micro", z, FAST)), columns=range(10))
    key = (a[2] == 1) & (a[3] == 3)
    assert np.allclose(a[key][5], b[key][5])  # forecasts at origin 3 unchanged
    assert not np.allclose(a[key][6], b[key][6])  # but the actual did change


def test_backtest_row_count():
    y = _seasonal(130)
    rows = _one_series(("A", "Micro", y, FAST))
    assert len(rows) == 2 * len(ORIGINS) * len(FAST)


def _info_and_lengths():
    rng = np.random.default_rng(0)
    ids = [f"M{i}" for i in range(2000)]
    cats = np.array(data.CATEGORIES)[rng.integers(0, 5, 2000)]
    info = pd.DataFrame({"M4id": ids, "category": cats, "SP": "Monthly"})
    return info, pd.Series(rng.integers(60, 400, 2000), index=ids)


def test_sample_is_deterministic_stratified_and_disjoint():
    info, lengths = _info_and_lengths()
    a = data.select_sample(info, lengths, per_category=20, seed=42)
    b = data.select_sample(info, lengths, per_category=20, seed=42)
    assert a.equals(b)
    assert (a.length >= data.MIN_LEN).all()
    assert a.groupby(["category", "split"]).size().nunique() == 1
    assert not set(a[a.split == "tuning"].M4id) & set(a[a.split == "frozen"].M4id)


def test_fingerprint_ignores_order():
    assert data.fingerprint(["a", "b", "c"]) == data.fingerprint(["c", "a", "b"])
    assert data.fingerprint(["a", "b"]) != data.fingerprint(["a", "c"])


def _rows(n_series=12, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n_series):
        y = _seasonal(130, growth=rng.normal(0, 0.002)) * np.exp(rng.normal(0, 0.03, 130))
        rows += _one_series((f"S{i}", "Micro", y, FAST))
    df = pd.DataFrame(rows, columns=["M4id", "category", "block", "m", "method", "forecast", "actual", "ytd", "seasonal_strength", "trend_strength"])
    df["pe"] = (df.forecast - df.actual) / df.actual
    df["ape"] = df.pe.abs()
    df["ape_unknown"] = (df.forecast - df.actual).abs() / (df.actual - df.ytd)
    df["log_ratio"] = np.log(df.actual / df.forecast)
    return df


def test_gain_of_a_method_against_itself_is_zero():
    df = _rows()
    point, lo, hi = rel_gain(df, "runrate_ytd", "runrate_ytd")
    assert point == pytest.approx(0) and lo <= 0 <= hi


def test_gain_detects_a_clearly_better_method():
    df = _rows()
    point, lo, hi = rel_gain(df, "seasonal_yoy", "runrate_ytd")
    assert point > 0.5 and lo > 0


def test_conformal_intervals_cover_at_the_nominal_level():
    rng = np.random.default_rng(1)
    d = pd.DataFrame({"method": "x", "m": 3, "log_ratio": rng.normal(0, 0.05, 4000), "forecast": 1.0, "actual": 1.0})
    q = conformal_calibrate(d.iloc[:2000], 0.8)
    cov = coverage(d.iloc[2000:], q)
    assert abs(cov.coverage.iloc[0] - 80) < 4


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(protocol, "LOCK", tmp_path / "frozen/lock.json")
    monkeypatch.setattr(protocol, "LOG", tmp_path / "frozen/access_log.jsonl")
    info, lengths = _info_and_lengths()
    return data.select_sample(info, lengths, per_category=10, seed=42)


def test_protocol_refuses_without_lock(sandbox):
    with pytest.raises(SystemExit, match="no lock"):
        protocol.evaluate_frozen(_rows(), sandbox)


def test_protocol_scores_once_then_refuses(sandbox):
    df = _rows()
    protocol.freeze(df, sandbox, "seasonal_yoy", 0.1)
    *_, verdict = protocol.evaluate_frozen(df, sandbox)
    assert verdict["passed"]
    with pytest.raises(SystemExit, match="already scored"):
        protocol.evaluate_frozen(df, sandbox)
    protocol.evaluate_frozen(df, sandbox, allow_repeat=True)
    log = [l for l in protocol.LOG.read_text().splitlines()]
    assert len(log) == 2 and '"repeat": true' in log[1]


def test_protocol_refuses_when_code_or_ids_change(sandbox, monkeypatch):
    df = _rows()
    protocol.freeze(df, sandbox, "seasonal_yoy", 0.1)
    original = protocol.code_hash
    monkeypatch.setattr(protocol, "code_hash", lambda: "changed")
    with pytest.raises(SystemExit, match="methods.py changed"):
        protocol.evaluate_frozen(df, sandbox)
    monkeypatch.setattr(protocol, "code_hash", original)
    other = sandbox.copy()
    other.loc[other.split == "frozen", "M4id"] = "X" + other.M4id
    with pytest.raises(SystemExit, match="frozen series set changed"):
        protocol.evaluate_frozen(df, other)


def test_second_freeze_is_refused(sandbox):
    df = _rows()
    protocol.freeze(df, sandbox, "seasonal_yoy", 0.1)
    with pytest.raises(SystemExit, match="lock already exists"):
        protocol.freeze(df, sandbox, "ets_damped", 0.1)
