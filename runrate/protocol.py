"""Freeze-and-score-once protocol (same discipline as llm-eval-protocol).

1. Tune on the tuning series only.  2. `freeze`: write the chosen method, the
pass/fail criterion, the id fingerprints, a hash of the method code and the
interval calibration, all derived from tuning data.  3. `evaluate-frozen` scores the
frozen series exactly once and refuses anything that changed since the lock."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

from . import data, methods
from .metrics import conformal_calibrate, coverage, rel_gain, summarize

LOCK = Path("frozen/lock.json")
LOG = Path("frozen/access_log.jsonl")


def code_hash() -> str:
    return hashlib.sha256(Path(methods.__file__).read_bytes()).hexdigest()[:16]


def freeze(tuning_df, sample, method: str, min_gain: float, level: float = 0.8, coverage_tol: float = 10.0):
    if LOCK.exists():
        raise SystemExit("Refused: a lock already exists. Delete frozen/ to start a new experiment.")
    lock = {
        "created": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "method": method,
        "baseline": methods.BASELINE,
        "criterion": {
            "min_rel_mape_gain_vs_baseline": min_gain,
            "ci_lower_bound_above": 0.0,
            "origins": [3, 6, 9],
            "interval_level": level,
            "coverage_tolerance_points": coverage_tol,
        },
        "tuning_ids": data.fingerprint(sample[sample.split == "tuning"].M4id),
        "frozen_ids": data.fingerprint(sample[sample.split == "frozen"].M4id),
        "methods_code_hash": code_hash(),
        "interval_calibration": conformal_calibrate(tuning_df, level),
    }
    data.save_json(lock, LOCK)
    return lock


def evaluate_frozen(frozen_df, sample, allow_repeat: bool = False):
    if not LOCK.exists():
        raise SystemExit("Refused: no lock yet. Run `freeze` first.")
    lock = json.loads(LOCK.read_text())
    if lock["methods_code_hash"] != code_hash():
        raise SystemExit("Refused: methods.py changed since the lock was written.")
    if lock["frozen_ids"] != data.fingerprint(sample[sample.split == "frozen"].M4id):
        raise SystemExit("Refused: the frozen series set changed since the lock.")
    repeat = LOG.exists() and any(json.loads(l)["method"] == lock["method"] for l in LOG.read_text().splitlines())
    if repeat and not allow_repeat:
        raise SystemExit("Refused: already scored once. A second look turns the frozen set into a tuning set. Use --allow-repeat to log a repeat.")

    crit, method, base = lock["criterion"], lock["method"], lock["baseline"]
    gains = {}
    for m in crit["origins"] + [None]:
        gains["all" if m is None else m] = rel_gain(frozen_df, method, base, m)
    cov = coverage(frozen_df[frozen_df.method == method], lock["interval_calibration"])
    gain_ok = {k: (v[0] >= crit["min_rel_mape_gain_vs_baseline"] and v[1] > crit["ci_lower_bound_above"]) for k, v in gains.items() if k != "all"}
    cov_ok = bool(((cov.coverage - 100 * crit["interval_level"]).abs() <= crit["coverage_tolerance_points"]).all())
    verdict = {"gain_ok": gain_ok, "coverage_ok": cov_ok, "passed": all(gain_ok.values()) and cov_ok}

    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a") as fh:
        fh.write(json.dumps({"at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "method": method, "repeat": repeat, "passed": verdict["passed"]}) + "\n")
    return lock, gains, cov, summarize(frozen_df), verdict
