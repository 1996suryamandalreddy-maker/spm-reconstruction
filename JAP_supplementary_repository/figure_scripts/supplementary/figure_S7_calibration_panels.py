"""Figure 9 - absolute metrology on the AFM calibration grating.

Three of the 21 Richard acquisitions are a 5 µm / 100 nm step-height standard,
scanned twice on one day and once two days later.  They are the only place in
the real-data collection where *absolute* accuracy can be checked instead of
self-consistency, and they had only ever been used as pictures.

    a  the grating, raw and reconstructed, with a profile through the steps
    b  step-height bias introduced by each method - the number a user reports
    c  agreement between the three repeat acquisitions, before and after
    d  the confidence model's failure mode: a step structure reads as a crash
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "analysis"), str(ROOT / "figure_scripts"), str(ROOT / "figure_scripts" / "manuscript")]

import _compat  # noqa: E402,F401
import afm_calibration as C  # noqa: E402
import figure_style as S  # noqa: E402

CSV = ROOT / "results" / "afm_calibration" / "afm_calibration_metrology.csv"
STORED = ROOT / "data" / "afm_richard" / "kalman_results"
OUT = ROOT / "figures" / "sources"
OUT.mkdir(parents=True, exist_ok=True)

SHOWCASE = "250315_Cali1_MOBO"
SHOW_MODEL = "M08_S2_CT_G0_P2"
NOMINAL_STEP_NM = 100.0

ORDER = ["M01_S2_C0_G0_P1", "M07_S2_CT_G0_P1", "M09_S2_CT_GC_P1",
         "M19_S6_C0_G0_P1", "M25_S6_CT_G0_P1", "M27_S6_CT_GC_P1",
         "M02_S2_C0_G0_P2", "M08_S2_CT_G0_P2", "M10_S2_CT_GC_P2",
         "M20_S6_C0_G0_P2", "M26_S6_CT_G0_P2", "M28_S6_CT_GC_P2",
         "tv", "nlm", "cs"]
SHORT = {m: (m.split("_")[0] if m.startswith("M") else m.upper()) for m in ORDER}
CONFIDENCE = {m: ("_CT_" in m) for m in ORDER}


def colour(method):
    if not method.startswith("M"):
        return S.MUTED
    return S.ORANGE if "_CT_" in method else S.BLUE


def panel_a(fig, cell):
    trace, _retrace, scan_um = C.load_raw(SHOWCASE)
    recon = C.load_reconstruction(SHOWCASE, SHOW_MODEL)
    sub = cell.subgridspec(1, 3, width_ratios=[1.0, 1.0, 1.45], wspace=0.28)

    lo, hi = np.percentile(C.plane_level(trace) * 1e9, [0.5, 99.5])
    for i, (title, image) in enumerate((("Raw trace", trace),
                                        (f"Reconstruction {SHORT[SHOW_MODEL]}", recon))):
        ax = fig.add_subplot(sub[0, i])
        ax.imshow(C.plane_level(image) * 1e9, cmap="afmhot", vmin=lo, vmax=hi,
                  extent=[0, scan_um, scan_um, 0], aspect="equal",
                  interpolation="nearest")
        ax.set_xticks([]); ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_color(S.PANEL_EDGE); spine.set_linewidth(0.7)
        ax.set_title(title, fontsize=7.4, color=S.INK, pad=2.5)
        if i == 0:
            ax.plot([scan_um - 6.0, scan_um - 1.0], [scan_um - 1.4] * 2,
                    color="white", linewidth=2.2, solid_capstyle="butt")
            ax.text(scan_um - 3.5, scan_um - 1.9, "5 µm", color="white",
                    fontsize=6.2, ha="center", va="bottom", weight="bold")

    ax = fig.add_subplot(sub[0, 2])
    x = np.linspace(0, scan_um, trace.shape[1])
    raw_profile = C.plane_level(trace).mean(axis=0) * 1e9
    rec_profile = C.plane_level(recon).mean(axis=0) * 1e9
    ax.plot(x, raw_profile, color=S.MUTED, linewidth=1.0, label="raw")
    ax.plot(x, rec_profile, color=S.BLUE, linewidth=1.3, label="reconstruction")
    low, high, _ = C.two_levels(trace)
    for level in (low * 1e9, high * 1e9):
        ax.axhline(level, color=S.VERMILLION, linewidth=0.8, linestyle="--", alpha=0.8)
    ax.annotate("", xy=(0.55, high * 1e9), xytext=(0.55, low * 1e9),
                arrowprops=dict(arrowstyle="<|-|>", color=S.VERMILLION,
                                linewidth=0.9, mutation_scale=6))
    ax.text(0.95, 0.5 * (low + high) * 1e9, f"{(high - low) * 1e9:.1f} nm",
            fontsize=6.6, color=S.VERMILLION, va="center")
    S.style_axis(ax)
    ax.set_xlim(0, scan_um)
    ax.set_xlabel("fast-scan position (µm)")
    ax.set_ylabel("height (nm)", labelpad=1.5)
    ax.set_title("mean profile, nominal pitch 5.000 µm", fontsize=7.2,
                 color=S.INK, pad=2.5)
    lo_y, hi_y = ax.get_ylim()
    ax.set_ylim(lo_y - 0.30 * (hi_y - lo_y), hi_y)
    ax.text(0.015, 0.085, "raw", transform=ax.transAxes, fontsize=6.4,
            color=S.MUTED, ha="left", va="center")
    ax.text(0.015, 0.030, "reconstruction", transform=ax.transAxes, fontsize=6.4,
            color=S.BLUE, ha="left", va="center")


def panel_b(ax, frame):
    base = frame[frame["method"] == "raw trace"].set_index("dataset")
    work = frame[frame["method"].isin(ORDER)].copy()
    work["bias"] = work.apply(
        lambda r: r.step_height_nm - base.loc[r.dataset, "step_height_nm"], axis=1)
    means = work.groupby("method")["bias"].mean().reindex(ORDER)
    spread = work.groupby("method")["bias"].std(ddof=1).reindex(ORDER)

    y = np.arange(len(ORDER))[::-1]
    ax.barh(y, means.values, height=0.62,
            color=[colour(m) for m in ORDER], zorder=3)
    ax.errorbar(means.values, y, xerr=spread.fillna(0).values, fmt="none",
                ecolor=S.INK, elinewidth=0.8, capsize=1.6, zorder=4)
    ax.axvline(0.0, color=S.RULE, linewidth=0.9, zorder=2)
    ax.axvspan(-1.0, 1.0, color=S.GREEN, alpha=0.10, zorder=1)
    S.style_axis(ax)
    ax.grid(axis="y", visible=False)
    ax.set_yticks(y)
    ax.set_yticklabels([SHORT[m] for m in ORDER], fontsize=6.5)
    ax.set_xlabel("step-height bias (nm)", labelpad=1.5)
    ax.set_xlim(-3.5, 13.5)
    ax.set_ylim(-0.75, len(ORDER) - 0.25)
    worst = means.idxmax()
    ax.annotate(f"{means[worst]:+.1f} nm", (means[worst], y[ORDER.index(worst)]),
                textcoords="offset points", xytext=(4, 0), fontsize=6.2,
                color=S.VERMILLION, va="center", weight="bold")
    ax.text(0.985, 0.015, "shaded band: within ±1 nm", transform=ax.transAxes,
            fontsize=5.9, color=S.TEXT, ha="right", va="bottom")


def panel_c(ax, frame):
    picks = ["raw trace", "M01_S2_C0_G0_P1", "M09_S2_CT_GC_P1"]
    labels = {"raw trace": "raw", "M01_S2_C0_G0_P1": "M01  no confidence",
              "M09_S2_CT_GC_P1": "M09  quality + lateral"}
    colours = {"raw trace": S.MUTED, "M01_S2_C0_G0_P1": S.BLUE,
               "M09_S2_CT_GC_P1": S.ORANGE}
    datasets = list(frame["dataset"].unique())
    x = np.arange(len(datasets))
    for i, method in enumerate(picks):
        block = frame[frame["method"] == method].set_index("dataset")
        values = [block.loc[d, "step_height_nm"] for d in datasets]
        ax.plot(x + (i - 1) * 0.13, values, "o-", color=colours[method],
                markersize=4.0, linewidth=1.1, zorder=4, label=labels[method])
        cv = float(np.std(values, ddof=1) / np.mean(values) * 100)
        ax.text(0.030, 0.46 - 0.080 * i, f"CV {cv:.1f} %", transform=ax.transAxes,
                fontsize=6.2, color=colours[method], ha="left", va="top")
    ax.axhline(NOMINAL_STEP_NM, color=S.VERMILLION, linewidth=0.9, linestyle="--")
    ax.text(0.985, 0.020, "nominal 100 nm", transform=ax.transAxes, fontsize=6.0,
            color=S.VERMILLION, ha="right", va="bottom")
    S.style_axis(ax)
    ax.set_xticks(x)
    ax.set_xticklabels(["MOBO1\n13 Mar", "MOBO3\n13 Mar", "Cali1\n15 Mar"], fontsize=6.4)
    ax.set_xlim(-0.5, len(datasets) - 0.35)
    ax.set_ylim(98.8, None)
    ax.set_ylabel("measured step (nm)", labelpad=1.5)
    ax.legend(fontsize=6.1, frameon=False, loc="upper right", handlelength=1.2,
              handletextpad=0.4, labelspacing=0.3, borderpad=0.15)


def panel_d(ax):
    trace, _r, scan_um = C.load_raw(SHOWCASE)
    profile = C.plane_level(trace).mean(axis=0) * 1e9
    x = np.linspace(0, scan_um, profile.size)

    with np.load(STORED / f"{SHOWCASE}_M08_S2_CT_G0_P2.npz", allow_pickle=False) as st:
        q_good = np.asarray(st["quality"], float)
    with np.load(STORED / "250313_CaliSample_MOBO3_M08_S2_CT_G0_P2.npz",
                 allow_pickle=False) as st:
        q_bad = np.asarray(st["quality"], float)

    lines_good = q_good.mean(axis=1) if q_good.ndim == 2 else q_good
    lines_bad = q_bad.mean(axis=1) if q_bad.ndim == 2 else q_bad

    ax.plot(np.arange(lines_good.size), lines_good, color=S.GREEN, linewidth=1.1,
            label="Cali1   mean q = %.2f" % lines_good.mean())
    ax.plot(np.arange(lines_bad.size), lines_bad, color=S.VERMILLION, linewidth=1.1,
            label="MOBO3  mean q = %.3f" % lines_bad.mean())
    ax.axhline(0.5, color=S.RULE, linewidth=0.8, linestyle=":")
    S.style_axis(ax)
    ax.set_ylim(-0.04, 1.08)
    ax.set_xlabel("scan line $k$")
    ax.set_ylabel("line confidence $q$", labelpad=1.5)
    ax.legend(fontsize=6.0, frameon=False, loc="upper right", handlelength=1.2,
              handletextpad=0.4, labelspacing=0.3, borderpad=0.15)
    ax.text(0.03, 0.30, "the same grating, two scans:\non one of them every line\n"
                        "reads as a failure",
            transform=ax.transAxes, fontsize=6.0, color=S.VERMILLION, va="top",
            linespacing=1.35)


def build():
    frame = pd.read_csv(CSV)
    S.use_paper_style()
    fig = plt.figure(figsize=(7.09, 5.45))
    gs = fig.add_gridspec(2, 3, height_ratios=[0.86, 0.98],
                          width_ratios=[0.90, 1.02, 1.08],
                          left=0.070, right=0.985, top=0.908, bottom=0.130,
                          hspace=0.58, wspace=0.42)

    panel_a(fig, gs[0, :])
    panel_b(fig.add_subplot(gs[1, 0]), frame)
    panel_c(fig.add_subplot(gs[1, 1]), frame)
    panel_d(fig.add_subplot(gs[1, 2]))

    S.panel_label(fig, 0.010, 0.955, "a",
                  "5 µm / 100 nm calibration standard, 20 µm field")
    S.panel_label(fig, 0.010, 0.470, "b", "Step-height bias")
    S.panel_label(fig, 0.330, 0.470, "c", "Three repeat acquisitions")
    S.panel_label(fig, 0.665, 0.470, "d", "Where the detector fails")

    fig.text(0.5, 0.012,
             "Blue: no confidence model.  Orange: threshold confidence.  Grey: classical baselines. "
             "The Gaussian-process baseline is off-scale in b (+525 nm) and omitted.\n"
             "Bias is measured against each acquisition's own raw reading; error bars are the spread "
             "over the three acquisitions.",
             fontsize=6.3, color=S.FOOTNOTE, ha="center", va="bottom", linespacing=1.45)

    png, pdf = S.save(fig, OUT / "figure_S7_panels")
    print("wrote", png.name, "and", pdf.name)


if __name__ == "__main__":
    build()
