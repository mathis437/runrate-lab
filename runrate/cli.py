"""Command line: python -m runrate <command>."""
from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from . import data, protocol
from .backtest import backtest
from .methods import BASELINE, METHODS
from .metrics import by_strength, rel_gain, summarize

CACHE = Path("data/cache")
SAMPLE = Path("data/sample_ids.csv")
UPSTREAM = Path("data/UPSTREAM.json")


def _download(url, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        print(f"downloading {url}")
        urllib.request.urlretrieve(url, dest)
    return dest


def cmd_fetch(args):
    train = _download(data.TRAIN_URL, CACHE / "Monthly-train.csv")
    info = pd.read_csv(_download(data.INFO_URL, CACHE / "M4-info.csv"))
    sha = data.sha256_file(train)
    if UPSTREAM.exists():
        pinned = json.loads(UPSTREAM.read_text())["monthly_train_sha256"]
        if pinned != sha:
            raise SystemExit(f"Upstream file changed (sha256 {sha[:12]} != pinned {pinned[:12]}).")
    if SAMPLE.exists():
        sample = pd.read_csv(SAMPLE)
        print(f"using committed sample ({len(sample)} series)")
    else:
        lengths = data.series_lengths(train)
        sample = data.select_sample(info, lengths, per_category=args.per_category, seed=args.seed)
        sample.to_csv(SAMPLE, index=False)
        data.save_json({"monthly_train_sha256": sha, "url": data.TRAIN_URL}, UPSTREAM)
    series = data.load_series(train, sample.M4id)
    np.savez_compressed(CACHE / "series.npz", **series)
    print(f"cached {len(series)} series -> {CACHE / 'series.npz'}")


def _load(split):
    sample = pd.read_csv(SAMPLE)
    z = np.load(CACHE / "series.npz")
    ids = sample[sample.split == split].M4id if split != "all" else sample.M4id
    cats = dict(zip(sample.M4id, sample.category))
    return sample, {i: z[i] for i in ids}, cats


def cmd_backtest(args):
    sample, series, cats = _load(args.split)
    df = backtest(series, cats)
    out = Path("reports") / f"backtest_{args.split}.csv"
    out.parent.mkdir(exist_ok=True)
    df.to_csv(out, index=False)
    print(f"{len(df)} rows -> {out}")


def cmd_tune(args):
    df = pd.read_csv("reports/backtest_tuning.csv")
    s = summarize(df)
    print(s.pivot(index="method", columns="m", values="mape").to_string())
    print()
    for meth in METHODS:
        if meth != BASELINE:
            g = rel_gain(df, meth)
            print(f"{meth:15s} gain vs {BASELINE}: {100*g[0]:5.1f}%  (95% CI {100*g[1]:.1f} to {100*g[2]:.1f})")
    print()
    print(by_strength(df).pivot(index="strength_band", columns="method", values="mape").to_string())


def cmd_freeze(args):
    sample = pd.read_csv(SAMPLE)
    df = pd.read_csv("reports/backtest_tuning.csv")
    lock = protocol.freeze(df, sample, args.method, args.min_gain)
    print(json.dumps({k: v for k, v in lock.items() if k != "interval_calibration"}, indent=2))


def cmd_evaluate(args):
    sample = pd.read_csv(SAMPLE)
    if not Path("reports/backtest_frozen.csv").exists():
        cmd_backtest(argparse.Namespace(split="frozen"))
    df = pd.read_csv("reports/backtest_frozen.csv")
    lock, gains, cov, summ, verdict = protocol.evaluate_frozen(df, sample, args.allow_repeat)
    lines = [f"# Frozen-set report: {lock['method']}", "", f"Baseline: `{lock['baseline']}`. Criterion: {json.dumps(lock['criterion'])}", ""]
    lines += ["## Gain vs baseline (relative MAPE reduction, 95% CI)", "", "| origin | gain | CI |", "|---|---|---|"]
    lines += [f"| {k} | {100*v[0]:.1f}% | {100*v[1]:.1f} to {100*v[2]:.1f} |" for k, v in gains.items()]
    lines += ["", "## Interval coverage", "", cov.to_markdown(index=False), "", "## All methods, frozen set", "", summ.to_markdown(index=False), "", f"**Verdict: {'PASSED' if verdict['passed'] else 'NOT PASSED'}** {json.dumps(verdict)}"]
    Path("reports/frozen_report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main(argv=None):
    p = argparse.ArgumentParser(prog="runrate")
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch"); f.add_argument("--per-category", type=int, default=60); f.add_argument("--seed", type=int, default=42); f.set_defaults(fn=cmd_fetch)
    b = sub.add_parser("backtest"); b.add_argument("--split", choices=["tuning", "frozen"], required=True); b.set_defaults(fn=cmd_backtest)
    sub.add_parser("tune").set_defaults(fn=cmd_tune)
    z = sub.add_parser("freeze"); z.add_argument("--method", required=True, choices=list(METHODS)); z.add_argument("--min-gain", type=float, default=0.10); z.set_defaults(fn=cmd_freeze)
    e = sub.add_parser("evaluate-frozen"); e.add_argument("--allow-repeat", action="store_true"); e.set_defaults(fn=cmd_evaluate)
    args = p.parse_args(argv)
    args.fn(args)
