"""M4 monthly series: sampling, deterministic split, fingerprints."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

M4_BASE = "https://raw.githubusercontent.com/Mcompetitions/M4-methods/master/Dataset/"
TRAIN_URL = M4_BASE + "Train/Monthly-train.csv"
INFO_URL = M4_BASE + "M4-info.csv"
CATEGORIES = ["Demographic", "Finance", "Industry", "Macro", "Micro"]
MIN_LEN = 120          # 10 years: 2 target years + 8 years of history
MAX_HISTORY = 240      # keep the last 20 years at most


def fingerprint(ids) -> str:
    return hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()[:16]


def select_sample(info: pd.DataFrame, lengths: pd.Series, per_category: int = 60, seed: int = 42):
    """Stratified sample of long series, split 50/50 into tuning and frozen sets.

    Returns a DataFrame [M4id, category, length, split]."""
    rng = np.random.default_rng(seed)
    info = info[(info.SP == "Monthly") & info.category.isin(CATEGORIES)]
    info = info.assign(length=info.M4id.map(lengths))
    info = info[info.length >= MIN_LEN]
    rows = []
    for cat in CATEGORIES:
        pool = sorted(info[info.category == cat].M4id)
        pick = list(rng.choice(pool, size=per_category, replace=False))
        half = per_category // 2
        for i, sid in enumerate(pick):
            rows.append((sid, cat, int(lengths[sid]), "tuning" if i < half else "frozen"))
    return pd.DataFrame(rows, columns=["M4id", "category", "length", "split"]).sort_values("M4id").reset_index(drop=True)


def load_sample_ids(path: str | Path = "data/sample_ids.csv") -> pd.DataFrame:
    return pd.read_csv(path)


def _values(fields) -> np.ndarray:
    return np.array([float(x) for x in fields if x.strip() not in ("", "NA", "nan")])


def series_lengths(train_csv: str | Path) -> pd.Series:
    out = {}
    with open(train_csv, newline="") as fh:
        rd = csv.reader(fh)
        next(rd)
        for row in rd:
            out[row[0]] = len(_values(row[1:]))
    return pd.Series(out)


def load_series(train_csv: str | Path, ids) -> dict[str, np.ndarray]:
    """Read only the requested rows of the M4 monthly training file."""
    ids = set(ids)
    out = {}
    with open(train_csv, newline="") as fh:
        rd = csv.reader(fh)
        next(rd)
        for row in rd:
            if row[0] in ids:
                out[row[0]] = _values(row[1:])[-MAX_HISTORY:]
                if len(out) == len(ids):
                    break
    return out


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def save_json(obj, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n")
