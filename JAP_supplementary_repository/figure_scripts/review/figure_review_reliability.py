"""Supplementary figure: reliability criteria (gap length / correlation length,
calibrated-interval decisions, alteration map, persistent tip change).
Reads results/review/reliability_*.csv."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "figure_scripts")]
import figure_style as S  # noqa: E402

RES = ROOT / "results" / "review"
COL = {"published": S.BLUE, "sr": S.VERMILLION}
LAB = {"published": "M07", "sr": "M07-SR"}
SURF_MK = {"smooth_red3_like": "o", "terraces": "s", "rough": "^", "nanoparticles": "D", "large_scale_plus_texture": "v"}


def main():
    S.use_paper_style()
    fig, axes = plt.subplots(1, 4, figsize=(7.09, 2.5))
    plt.subplots_adjust(left=0.085, right=0.99, top=0.86, bottom=0.30, wspace=0.62)

    g = pd.read_csv(RES / "reliability_gap_and_alteration.csv")
    gg = g[g.case.isin(["one_failed_line", "gap_2", "gap_4", "gap_8", "gap_16", "gap_32"])]
    ax = axes[0]; S.style_axis(ax)
    for v in ("published", "sr"):
        for s, mk in SURF_MK.items():
            q = gg[(gg.variant == v) & (gg.surface == s)]
            ax.plot(q.gap_over_ly, q.rmse_damaged_rel, mk, color=COL[v], ms=2.8, alpha=0.8, mfc="none" if v == "sr" else COL[v])
    ax.axvline(1.0, color=S.RULE, lw=0.8, ls="--")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("gap length / ℓ_y (from data)"); ax.set_ylabel("failed RMSE / surface s.d.", fontsize=7.5)

    ax = axes[1]; S.style_axis(ax)
    p = pd.read_csv(RES / "reliability_pixel_decisions.csv")
    for v in ("published", "sr"):
        q = p[(p.variant == v) & (p.set == "heldout") & (p.region == "all") & (p.interval == "calibrated")].sort_values("tolerance")
        ax.plot(q.tolerance, q.frac_flagged, "--", marker="s", color=COL[v], ms=3, mfc="white")
        ax.plot(q.tolerance, q.error_rate_when_accepted.fillna(0), "-", marker="o", color=COL[v], ms=3)
    ax.axhline(0.05, color=S.RULE, lw=0.8, ls=":")
    ax.set_xlabel("tolerance τ"); ax.set_ylabel("fraction of pixels")
    ax.text(0.98, 0.55, "□ flagged unreliable\n● |e|>τ among accepted", transform=ax.transAxes, ha="right", va="top", fontsize=5.6, color=S.TEXT)

    ax = axes[2]; S.style_axis(ax)
    for v in ("published", "sr"):
        q = gg[gg.variant == v].groupby("gap")[["alteration_recall", "alteration_intact_frac"]].mean()
        ax.plot(q.index, q.alteration_recall, "o-", color=COL[v], ms=3)
        ax.plot(q.index, q.alteration_intact_frac, "s--", color=COL[v], ms=3, mfc="white")
    ax.set_xscale("log", base=2); ax.set_xticks([1, 4, 16]); ax.set_xticklabels(["1", "4", "16"])
    ax.set_ylim(-0.02, 1.02); ax.set_xlabel("consecutive failed lines"); ax.set_ylabel("fraction marked altered")

    ax = axes[3]; S.style_axis(ax)
    t = pd.read_csv(RES / "reliability_tip_change.csv")
    for i, sc in enumerate(("clean", "crash", "tip")):
        for j, v in enumerate(("published", "sr")):
            q = t[(t.scenario == sc) & (t.variant == v)].change_stat
            ax.plot(np.full(len(q), i + (j - 0.5) * 0.25), q, "o", color=COL[v], ms=2.5, alpha=0.8)
    ax.set_xticks([0, 1, 2]); ax.set_xticklabels(["clean", "8-line\ncrash", "tip\nchange"], fontsize=6.6)
    ax.set_ylabel("persistent-change statistic")
    h = [plt.Line2D([], [], color=COL[v], marker="o", lw=1.5, label=LAB[v]) for v in ("published", "sr")]
    fig.legend(handles=h, ncol=2, frameon=False, loc="lower center", fontsize=7)
    for ax, letter in zip(axes, "abcd"):
        ax.text(-0.42, 1.08, letter, transform=ax.transAxes, weight="bold", fontsize=10.5, color=S.INK)
    return S.save(fig, ROOT / "figures" / "sources" / "review" / "figure_review_reliability")


if __name__ == "__main__":
    print(main())
