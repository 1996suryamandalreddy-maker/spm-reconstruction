"""Corrected Figure 5(e): empirical interval coverage on ONE stated case set.

Reason for the correction (pre-submission review, 2026-09-01)
------------------------------------------------------------
The published panel (e) drew its "Kalman posterior (raw sigma)" and "Gaussian
process" curves from analysis/results/uncertainty_comparison.csv (12 crash-gap
benchmark cases) but its "Kalman, validation-calibrated" curve from
results/uncertainty_calibration/coverage_summary.csv (54 held-out cases).  The
two raw-sigma quantities differ - 0.8206 versus 0.7362 at nominal 0.95 - so the
panel appeared to contradict Sec. 3.3 and Table S4, which quote the 54-case
value.  Both numbers are correct; they are different samples.

This script redraws the panel with raw and calibrated coverage taken from the
same 54-case held-out split, and moves the Gaussian-process comparison to a
clearly labelled second axis on the 12-case benchmark.  Nothing is recomputed;
both series are read from the existing frozen tables.
"""
from __future__ import annotations

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import figure_style as S  # noqa: E402

HELDOUT = ROOT / "results" / "uncertainty_calibration" / "coverage_comparison_heldout.csv"
BENCH = HERE / "results" / "uncertainty_comparison.csv"
OUT = HERE / "figures"
OUT.mkdir(exist_ok=True)


def held_out(ax):
    df = pd.read_csv(HELDOUT)
    df = df[(df["region"] == "all") & (df["split"] == "test")]
    ax.plot([0, 1], [0, 1], color=S.RULE, linewidth=0.9, linestyle="--", zorder=1)
    for method, color, marker, label in (
            ("raw_gaussian", S.BLUE, "o-", "raw σ (uncalibrated)"),
            ("validation_calibrated", S.GREEN, "s--", "validation-calibrated")):
        blk = df[df["method"] == method].sort_values("nominal")
        ax.plot(blk["nominal"], blk["observed"], marker, color=color,
                markersize=3.4, linewidth=1.5, zorder=4, label=label)
        for x, y in zip(blk["nominal"], blk["observed"]):
            if abs(x - 0.95) < 1e-9:
                ax.annotate(f"{y:.3f}", (x, y), textcoords="offset points",
                            xytext=(-2, -11 if method == "raw_gaussian" else 5),
                            fontsize=6.0, color=color, ha="right")
    S.style_axis(ax)
    ax.set_xlim(0.45, 1.0)
    ax.set_ylim(0.4, 1.0)
    ax.set_xlabel("nominal interval")
    ax.set_ylabel("empirical coverage")
    ax.set_title("54 held-out calibration-split cases\n(the values quoted in the text)",
                 fontsize=6.9, color=S.MUTED, linespacing=1.3)
    ax.legend(fontsize=6.1, frameon=False, loc="upper left", handlelength=1.5,
              handletextpad=0.45, borderpad=0.15, labelspacing=0.35)
    ax.text(0.985, 0.435, "over-confident\nbelow the diagonal", ha="right",
            va="bottom", fontsize=6.1, color=S.MUTED, linespacing=1.3)


def benchmark(ax):
    unc = pd.read_csv(BENCH)
    ax.plot([0, 1], [0, 1], color=S.RULE, linewidth=0.9, linestyle="--", zorder=1)
    for estimator, color, label in (("kalman_raw", S.BLUE, "Kalman raw σ"),
                                    ("gp", S.PURPLE, "Gaussian process")):
        blk = unc[(unc["estimator"] == estimator) & (unc["region"] == "all")]
        curve = blk.groupby("nominal")["observed"].mean()
        ax.plot(curve.index, curve.values, "o-", color=color, markersize=3.4,
                linewidth=1.5, zorder=4, label=label)
        ax.annotate(f"{curve.loc[0.95]:.3f}", (0.95, curve.loc[0.95]),
                    textcoords="offset points", xytext=(-2, 5), fontsize=6.0,
                    color=color, ha="right")
    S.style_axis(ax)
    ax.set_xlim(0.45, 1.0)
    ax.set_ylim(0.4, 1.0)
    ax.set_xlabel("nominal interval")
    ax.set_ylabel("empirical coverage")
    ax.set_title("12 crash-gap benchmark cases\n(raw σ only; no calibration applied)",
                 fontsize=6.9, color=S.MUTED, linespacing=1.3)
    ax.legend(fontsize=6.1, frameon=False, loc="upper left", handlelength=1.5,
              handletextpad=0.45, borderpad=0.15, labelspacing=0.35)


def main() -> None:
    S.use_paper_style()
    fig = plt.figure(figsize=(7.09, 3.05))
    gs = fig.add_gridspec(1, 2, left=0.088, right=0.975, top=0.80, bottom=0.175,
                          wspace=0.30)
    held_out(fig.add_subplot(gs[0, 0]))
    benchmark(fig.add_subplot(gs[0, 1]))
    S.panel_label(fig, 0.010, 0.945, "a", "Held-out split: raw versus calibrated")
    S.panel_label(fig, 0.512, 0.945, "b", "Benchmark split: raw σ only")
    png, pdf = S.save(fig, OUT / "figure_s5_coverage_by_case_set")
    print(f"wrote {png.name} and {pdf.name}")


if __name__ == "__main__":
    main()
