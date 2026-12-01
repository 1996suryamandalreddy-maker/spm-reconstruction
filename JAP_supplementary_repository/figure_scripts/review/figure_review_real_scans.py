"""Supplementary figure: preservation and recovery on real AFM acquisitions.
Reads results/review/real_injection.csv, real_grating_preservation.csv."""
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
M = [("injected_input", "Injected input", S.MUTED, ":"), ("m07", "M07", S.BLUE, "-"),
     ("m07_adaptive", "M07-SR", S.VERMILLION, "-"), ("interp_auto", "Interp., M07 mask", S.ORANGE, "-"),
     ("interp_auto_adaptive", "Interp., M07-SR mask", S.ORANGE, "-."), ("interp_true", "Interp., true mask", S.GREEN, "--"),
     ("m07_true", "M07, true mask", S.BLUE, "--")]


def _curve(ax, frame, value, keys, log=True):
    for key, lab, col, ls in M:
        if key not in keys:
            continue
        q = frame[frame.method == key].groupby("width")[value].median()
        ax.plot(q.index, q.values, ls, color=col, marker="o", ms=2.6, label=lab)
    ax.set_xscale("log", base=2); ax.set_xticks([1, 4, 8, 16]); ax.set_xticklabels(["1", "4", "8", "16"])
    if log:
        ax.set_yscale("log")
    ax.set_xlabel("injected failed lines")


def main():
    S.use_paper_style()
    inj = pd.read_csv(RES / "real_injection.csv")
    inj["rel"] = inj.band_rmse_vs_original_nm / inj.local_roughness_nm
    inj["ratio"] = inj.band_rmse_vs_retrace_nm / inj.floor_trace_vs_retrace_nm
    keys = [m[0] for m in M]
    fig, axes = plt.subplots(2, 2, figsize=(7.09, 5.0))
    plt.subplots_adjust(left=0.13, right=0.98, top=0.94, bottom=0.17, wspace=0.36, hspace=0.62)
    axes = axes.ravel()

    ax = axes[0]; S.style_axis(ax)
    _curve(ax, inj[inj.kind == "crash"], "rel", keys)
    ax.set_ylabel("band RMSE / local roughness"); ax.set_title("crash, vs. original (21)", fontsize=7.2)
    ax = axes[1]; S.style_axis(ax)
    c = inj[(inj.kind == "crash") & inj.ratio.notna()]
    _curve(ax, c, "ratio", [k for k in keys if k != "injected_input"])
    ax.axhline(1.0, color=S.RULE, lw=0.8)
    ax.set_ylabel("band RMSE vs. retrace / floor"); ax.set_title(f"crash, vs. retrace ({c.dataset.nunique()})", fontsize=7.2)
    ax = axes[2]; S.style_axis(ax)
    _curve(ax, inj[inj.kind == "saturation"], "rel", keys)
    ax.set_ylabel("band RMSE / local roughness"); ax.set_title("saturation, vs. original (21)", fontsize=7.2)

    ax = axes[3]; S.style_axis(ax)
    g = pd.read_csv(RES / "real_grating_preservation.csv")
    g = g[g.method.isin(["m07", "m07_adaptive"])]
    short = {"250313_CaliSample_MOBO1": "MOBO1", "250313_CaliSample_MOBO3": "MOBO3", "250315_Cali1_MOBO": "Cali1"}
    lab = [f"{short[d]}\n{p}" for d, p in zip(g[g.method == "m07"].dataset, g[g.method == "m07"].pass_)]
    x = np.arange(len(lab))
    for i, (m, col) in enumerate((("m07", S.BLUE), ("m07_adaptive", S.VERMILLION))):
        q = g[g.method == m]
        ax.bar(x + (i - 0.5) * 0.38, q.edge_shift_rms_nm, 0.36, color=col)
        ax.plot(x + (i - 0.5) * 0.38, np.abs(q.step_change_nm), "k_", ms=6, mew=1.3)
    ax.set_xticks(x); ax.set_xticklabels(lab, rotation=0, fontsize=6.4)
    ax.set_ylabel("nm"); ax.set_title("clean grating scans: edge RMS shift (bars), |Δ step| (–)", fontsize=7.0)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, ncol=4, frameon=False, loc="lower center", fontsize=6.4)
    # Panel letters: placed left of each panel's y-axis label (not at a fixed axes offset, which put
    # "a" and "c" on top of the longer log-axis labels), level with the panel titles.
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    inv = fig.transFigure.inverted()
    for ax, letter in zip(axes, "abcd"):
        x0 = inv.transform(ax.get_tightbbox(renderer).p0)[0]
        y1 = inv.transform(ax.title.get_window_extent(renderer).p1)[1]
        fig.text(x0 - 0.004, y1, letter, ha="right", va="top", weight="bold", fontsize=10.5, color=S.INK)
    return S.save(fig, ROOT / "figures" / "sources" / "review" / "figure_review_real_scans")


if __name__ == "__main__":
    print(main())
