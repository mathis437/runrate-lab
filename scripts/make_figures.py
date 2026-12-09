"""Figures for the README. Reads reports/backtest_*.csv, writes docs/*.png."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runrate.metrics import rel_gain, summarize  # noqa: E402

INK, MUTED, BLUE, GREEN, RED, AMBER = "#1f2937", "#6b7280", "#2563eb", "#059669", "#dc2626", "#d97706"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})
OUT = Path("docs"); OUT.mkdir(exist_ok=True)
tun = pd.read_csv("reports/backtest_tuning.csv"); fro = pd.read_csv("reports/backtest_frozen.csv")
allr = pd.concat([tun, fro])
COL = {"runrate_ytd": RED, "seasonal_yoy": AMBER, "ets_damped": GREEN}
LAB = {"runrate_ytd": "Run rate (YTD average)", "seasonal_yoy": "Last year's shape x YTD growth", "ets_damped": "Holt-Winters (damped)"}


def fig_origin():
    s = summarize(fro)
    fig, ax = plt.subplots(1, 2, figsize=(10, 4), sharex=True)
    for k, col, ttl in [(0, "mape", "Error on the full-year total"), (1, "mape_unknown", "Error on the part of the year not yet known")]:
        for meth in COL:
            d = s[s.method == meth]
            ax[k].plot(d.m, d[col], "o-", color=COL[meth], lw=2.4, label=LAB[meth])
        ax[k].set_title(ttl, color=INK, fontsize=11, loc="left")
        ax[k].set_xticks([3, 6, 9]); ax[k].set_xlabel("months of the year already elapsed"); ax[k].set_ylabel("mean absolute % error")
        ax[k].set_ylim(0, 8); ax[k].grid(axis="y", alpha=.25)
    ax[0].legend(frameon=False, fontsize=9, loc="upper right")
    ax[0].annotate("looks better and better...", (9, 1.18), (5.6, 3.9), color=MUTED, fontsize=9, arrowprops=dict(arrowstyle="->", color=MUTED))
    ax[1].annotate("...while the unknown part\nbarely gets easier", (9, 4.94), (5.2, 7.0), color=MUTED, fontsize=9, arrowprops=dict(arrowstyle="->", color=MUTED))
    fig.suptitle("A run rate looks accurate late in the year only because most of the year is already known", x=0.01, ha="left", fontsize=12, color=INK, fontweight="bold")
    fig.text(0.01, 0.005, f"Frozen set, {fro.M4id.nunique()} series x 2 years, one score per method.", color=MUTED, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95)); fig.savefig(OUT / "error_by_origin.png", dpi=170); plt.close(fig)


def fig_gain():
    rows = []
    for m in (3, 6, 9, None):
        rows.append(("all origins" if m is None else f"month {m}",) + rel_gain(fro, "ets_damped", m=m))
    fig, ax = plt.subplots(figsize=(8.6, 3.4))
    for i, (lab, p, lo, hi) in enumerate(rows[::-1]):
        ax.plot([100 * lo, 100 * hi], [i, i], color=BLUE, lw=3, solid_capstyle="round")
        ax.plot(100 * p, i, "o", color=BLUE, ms=9)
        ax.text(100 * hi + 1.2, i, f"{100*p:.1f}%  [{100*lo:.1f}, {100*hi:.1f}]", va="center", fontsize=9, color=INK)
    ax.axvline(10, color=RED, ls="--", lw=1.4); ax.set_ylim(-0.8, 3.5); ax.text(10.6, -0.62, "pre-registered bar: 10%", color=RED, fontsize=9)
    ax.axvline(0, color=MUTED, lw=1)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows[::-1]])
    ax.set_xlim(-5, 62); ax.set_xlabel("MAPE reduction of Holt-Winters vs the run rate (95% bootstrap CI)")
    ax.set_title("It passed, but month 6 only just clears zero", loc="left", fontsize=12, fontweight="bold", color=INK)
    fig.tight_layout(); fig.savefig(OUT / "frozen_gain.png", dpi=170); plt.close(fig)


def fig_season():
    bands = [(0, .3, "weak\n(< 0.3)"), (.3, .6, "medium\n(0.3 to 0.6)"), (.6, 1.01, "strong\n(> 0.6)")]
    meths = ["runrate_ytd", "seasonal_yoy", "ets_damped"]
    fig, ax = plt.subplots(figsize=(8.6, 4))
    w = 0.26
    for j, meth in enumerate(meths):
        vals = []
        for lo, hi, _ in bands:
            d = allr[(allr.method == meth) & (allr.seasonal_strength >= lo) & (allr.seasonal_strength < hi)]
            vals.append(100 * d.ape.mean())
        b = ax.bar(np.arange(3) + (j - 1) * w, vals, w, color=COL[meth], label=LAB[meth])
        for r, v in zip(b, vals):
            ax.text(r.get_x() + r.get_width() / 2, v + .05, f"{v:.1f}", ha="center", fontsize=8.5, color=INK)
    ax.set_xticks(range(3)); ax.set_xticklabels([b[2] for b in bands])
    ax.set_xlabel("seasonal strength of the series (STL, 0 = none, 1 = pure seasonality)"); ax.set_ylabel("mean absolute % error")
    ax.legend(frameon=False, fontsize=9); ax.grid(axis="y", alpha=.25)
    ax.set_title("With strong seasonality, a flat run rate has twice the error", loc="left", fontsize=12, fontweight="bold", color=INK)
    fig.text(0.01, 0.005, "Exploratory (post-hoc split on all 300 series, tuning and frozen pooled).", color=MUTED, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(OUT / "seasonality.png", dpi=170); plt.close(fig)


if __name__ == "__main__":
    fig_origin(); fig_gain(); fig_season(); print("figures written to docs/")
