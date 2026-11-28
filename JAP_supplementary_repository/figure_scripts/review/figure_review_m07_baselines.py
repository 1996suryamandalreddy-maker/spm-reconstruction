"""Proposed revised Figure 5: matched single-pass comparison with primary M07.

Reads results/review/m07_crash_benchmark.csv and the M07 calibration tables
written by analysis/run_review_m07_benchmark.py and
analysis/run_review_m07_calibration.py; panel (a) regenerates one benchmark
case (smooth_red3_like, gap_8) because the benchmark stores metrics, not images.
Writes figures/sources/review/figure_review_m07_baselines.{png,pdf}.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "analysis"), str(ROOT / "figure_scripts")]
import figure_style as S  # noqa: E402
import case_bench as cb  # noqa: E402
import review_common as rc  # noqa: E402
from baselines import BASELINES  # noqa: E402

RES = ROOT / "results" / "review"
OUT = ROOT / "figures" / "sources" / "review"
GAPS = ["one_failed_line", "gap_2", "gap_4", "gap_8", "gap_16", "gap_32"]

SERIES = [  # (method, mask_source, label, colour, linestyle, marker)
    ("input", "none", "Unprocessed trace", S.MUTED, ":", None),
    ("m07", "auto", "M07, blind", S.BLUE, "-", "o"),
    ("m07_sr", "auto", "M07-SR, blind", S.VERMILLION, "-", "s"),
    ("interp", "auto", "Line interp., M07 mask", S.ORANGE, "-", "^"),
    ("interp", "true", "Line interp., true mask", S.ORANGE, "--", None),
    ("tv", "blind", "TV, no mask", S.GREEN, ":", "x"),
    ("tv", "true", "TV, true mask", S.GREEN, "--", None),
    ("m07", "true", "M07, true mask", S.BLUE, "--", None),
]


def panel_a(fig, rect):
    spec = next(c for c in cb.CASES if c["name"] == "gap_8")
    si = cb.SURFACES.index("smooth_red3_like")
    data, tm, _, _ = cb.make_case("smooth_red3_like", spec, cb.BASE_SEED + 1000 * si + cb.CASES.index(spec))
    truth = np.asarray(data.true_surface, float); obs = np.asarray(data.forward, float)
    dmg = np.asarray(tm) > 0
    scan = rc.single_pass(obs)
    m07 = rc.run_m07(scan); sr = rc.run_m07_adaptive(scan)
    params = json.loads((ROOT / "results/baselines/baseline_hyperparameters.json").read_text())["chosen"]
    tiles = [("Ground truth", truth), ("Trace (input)", obs), ("M07", m07.reconstructed),
             ("M07-SR", sr.reconstructed),
             ("Interp., M07 mask", rc.line_interpolate(obs, rc.detected_line_mask(m07.quality))),
             ("TV, true mask", BASELINES["tv"](obs, dmg, **params["tv"]))]
    gs = fig.add_gridspec(2, len(tiles), left=rect[0], right=rect[0] + rect[2], bottom=rect[1],
                          top=rect[1] + rect[3], hspace=0.08, wspace=0.05, height_ratios=[1, 1])
    for i, (title, img) in enumerate(tiles):
        ax = fig.add_subplot(gs[0, i]); ax.imshow(img, cmap="viridis", vmin=0, vmax=1, aspect="auto", interpolation="nearest")
        ax.set_xticks([]); ax.set_yticks([]); ax.set_title(title, fontsize=7.0, pad=2)
        if i == 0:
            ax.set_ylabel("height", fontsize=6.5)
            continue
        ax2 = fig.add_subplot(gs[1, i]); ax2.imshow(np.abs(np.asarray(img, float) - truth), cmap="magma", vmin=0, vmax=0.3,
                                                     aspect="auto", interpolation="nearest")
        ax2.set_xticks([]); ax2.set_yticks([])
        if i == 1:
            ax2.set_ylabel("|error|", fontsize=6.5)


def main():
    S.use_paper_style()
    f = pd.read_csv(RES / "m07_crash_benchmark.csv")
    g = f[f.case.isin(GAPS)]
    fig = plt.figure(figsize=(7.09, 8.2), facecolor="white")
    panel_a(fig, [0.07, 0.74, 0.91, 0.215])

    ax = fig.add_axes([0.10, 0.47, 0.37, 0.21]); S.style_axis(ax)
    for m, src, lab, col, ls, mk in SERIES:
        q = g[(g.method == m) & (g.mask_source == src)].groupby("gap_width_lines").rmse_damaged.mean()
        ax.plot(q.index, q.values, ls, color=col, marker=mk, ms=3.2, lw=1.3, label=lab)
    ax.set_xscale("log", base=2); ax.set_yscale("log")
    ax.set_xticks([1, 2, 4, 8, 16, 32]); ax.set_xticklabels(["1", "2", "4", "8", "16", "32"])
    ax.set_xlabel("consecutive failed lines"); ax.set_ylabel("failed-region RMSE")
    ax.legend(fontsize=5.6, frameon=False, ncol=2, loc="upper left", bbox_to_anchor=(-0.05, -0.2), columnspacing=0.8)

    ax = fig.add_axes([0.61, 0.47, 0.36, 0.21]); S.style_axis(ax)
    summ = g.groupby(["method", "mask_source"])[["rmse_damaged", "intact_rmse_change"]].mean().reset_index()
    style = {"blind": ("x", None), "none": ("D", None), "auto": ("o", None), "auto_sr": ("o", "white"), "true": ("s", "white")}
    cols = {"input": S.MUTED, "m07": S.BLUE, "m07_sr": S.VERMILLION, "interp": S.ORANGE, "tv": S.GREEN,
            "nlm": "#8C6D31", "cs": S.PINK, "gp": S.PURPLE, "restore_m07": "#2B83BA", "restore_m07_sr": "#F4A582"}
    for _, r in summ.iterrows():
        if r.method not in cols or r.mask_source not in style or r.mask_source.startswith("auto_q"):
            continue
        if r.method == "input" or r.rmse_damaged > 0.3:
            continue  # blind baselines (no recovery) are off-scale; listed in Table S10
        mk, face = style[r.mask_source]
        ax.plot(r.intact_rmse_change, r.rmse_damaged, mk, color=cols[r.method], mfc=face or cols[r.method],
                mec=cols[r.method], ms=5, mew=1.0)
    ax.axvline(0, color=S.RULE, lw=0.8)
    ax.set_xlabel("intact-region RMSE change"); ax.set_ylabel("failed-region RMSE")
    h = [Line2D([], [], color=cols[k], marker="o", ls="", label=l) for k, l in
         (("m07", "M07"), ("m07_sr", "M07-SR"), ("interp", "line interp."), ("tv", "TV"), ("nlm", "NLM"),
          ("cs", "CS"), ("gp", "GP"), ("restore_m07", "M07, flagged only"),
          ("restore_m07_sr", "M07-SR, flagged only"))]
    h += [Line2D([], [], color="0.3", marker=m, mfc=fc, ls="", label=l) for m, fc, l in
          (("o", "0.3", "M07 mask"), ("o", "white", "M07-SR mask"), ("s", "white", "true mask"))]
    ax.legend(handles=h, fontsize=5.4, frameon=False, ncol=3, loc="upper left", bbox_to_anchor=(-0.12, -0.2), handletextpad=0.15, columnspacing=0.5)

    ax = fig.add_axes([0.10, 0.06, 0.37, 0.21]); S.style_axis(ax)
    ax.plot([0.45, 1], [0.45, 1], "--", color="0.6", lw=0.9)
    for tag, col, lab in (("m07", S.BLUE, "M07"), ("m07_sr", S.VERMILLION, "M07-SR")):
        c = pd.read_csv(RES / f"{tag}_calibration_coverage.csv")
        for setn, meth, ls, mk in (("heldout_test", "raw_gaussian", ":", "o"), ("heldout_test", "calibrated", "-", "o"),
                                   ("crash_benchmark_transfer", "calibrated", "--", "s")):
            q = c[(c.set == setn) & (c.method == meth) & (c.region == "damaged")].sort_values("nominal")
            ax.plot(q.nominal, q.observed, ls, color=col, marker=mk, ms=3, lw=1.2)
    ax.set(xlabel="nominal coverage", ylabel="empirical coverage (failed pixels)", xlim=(0.45, 1), ylim=(0.45, 1))
    h = [Line2D([], [], color=S.BLUE, label="M07"), Line2D([], [], color=S.VERMILLION, label="M07-SR"),
         Line2D([], [], color="0.3", ls=":", label="raw, held-out"), Line2D([], [], color="0.3", label="calibrated, held-out"),
         Line2D([], [], color="0.3", ls="--", marker="s", ms=3, label="calibrated, crash benchmark")]
    ax.legend(handles=h, fontsize=5.8, frameon=False, loc="lower right")

    ax = fig.add_axes([0.61, 0.06, 0.36, 0.21]); S.style_axis(ax)
    d = pd.read_csv(RES / "m07_crash_detection.csv")
    tab = d.groupby(["detector", "threshold"])[["tp", "fp", "fn"]].sum().reset_index()
    labels = [f"CT q<{t:.1f}" for t in tab[tab.detector == "published_CT"].threshold] + ["SR q<0.5"]
    fp = list(tab[tab.detector == "published_CT"].fp) + list(tab[tab.detector == "self_referenced"].fp)
    fn = list(tab[tab.detector == "published_CT"].fn) + list(tab[tab.detector == "self_referenced"].fn)
    x = np.arange(len(labels))
    ax.bar(x - 0.18, fp, 0.36, color=S.ORANGE, label="false-flagged lines")
    ax.bar(x + 0.18, fn, 0.36, color=S.BLUE, label="missed failed lines")
    ax.set_yscale("symlog", linthresh=10); ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=6.6)
    ax.set_ylabel("lines (60 cases)"); ax.legend(fontsize=6, frameon=False)
    tp = int(tab.tp.iloc[0]); ax.set_title(f"{tp} truly failed lines; none missed at any setting", fontsize=7, color=S.TEXT)
    for letter, x0, y0 in (("a", 0.01, 0.97), ("b", 0.01, 0.695), ("c", 0.52, 0.695), ("d", 0.01, 0.285), ("e", 0.52, 0.285)):
        fig.text(x0, y0, letter, weight="bold", fontsize=11, color=S.INK)
    return S.save(fig, OUT / "figure_review_m07_baselines")


if __name__ == "__main__":
    print(main())
