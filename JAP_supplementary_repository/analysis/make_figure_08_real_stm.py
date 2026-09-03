"""Figure 8 - lattice fidelity on real STM data.

Section 3.4 lists "preservation of lattice or calibration structures" as a
real-data criterion, and `SPM/kalman_results/REPORT.md` concludes that on the
six corruptSTM acquisitions "reconstruction accuracy cannot be measured".  It
can: these are atomic-resolution images of crystalline surfaces, so the lattice
itself is the reference.  Track the raw image's own Bragg peaks through each
reconstruction and the question becomes answerable without any ground truth.

Panels
    a  one acquisition in real space and reciprocal space, raw against three
       corrections, so the lattice peaks and the streak axis are both visible
    b  the trade-off that matters: how much lattice survives against how much
       line artifact is removed
    c  what each method suppresses, by spectral band
    d  measured lattice period against the accepted value for the two surfaces
       where the reconstruction is unambiguous
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LogNorm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import figure_style as S  # noqa: E402
import stm_lattice as L  # noqa: E402
from baselines import BASELINES  # noqa: E402
from run_stm_lattice import baseline_params  # noqa: E402

CSV = HERE / "results" / "stm_lattice_metrics.csv"
OUT = HERE / "figures"
OUT.mkdir(exist_ok=True)

SHOWCASE = "Si100-Ge-3"          # REPORT.md's strongest artifact case
SHOW_KALMAN = "M27_S6_CT_GC_P1"

METHODS = ["M01_S2_C0_G0_P1", "M07_S2_CT_G0_P1", "M09_S2_CT_GC_P1",
           "M19_S6_C0_G0_P1", "M25_S6_CT_G0_P1", "M27_S6_CT_GC_P1",
           "tv", "nlm", "cs", "gp"]
SHORT = {"M01_S2_C0_G0_P1": "M01", "M07_S2_CT_G0_P1": "M07",
         "M09_S2_CT_GC_P1": "M09", "M19_S6_C0_G0_P1": "M19",
         "M25_S6_CT_G0_P1": "M25", "M27_S6_CT_GC_P1": "M27",
         "tv": "TV", "nlm": "NLM", "cs": "CS", "gp": "GP"}
COLOR = {m: (S.BLUE if m.startswith("M") else
             {"tv": S.GREEN, "nlm": S.ORANGE, "cs": S.PINK, "gp": S.PURPLE}[m])
         for m in METHODS}

# Accepted surface periodicities, for the two images where the measured peak
# matches an unambiguous reconstruction.
LITERATURE_NM = {
    "Si100-Ge-1": (0.768, "Si(100)-2×1 dimer-row spacing, 2a"),
    "Si111-1": (0.665, "Si(111)-7×7 adatom spacing, √3·a"),
}
NOMINAL_ONLY = {"Si100-Ge-2", "Si100-Ge-3", "AuSi111-1", "AuSi111-3"}


# ── panel a ───────────────────────────────────────────────────────────────────
def showcase_images():
    raw = L.load_raw(SHOWCASE)
    sigma = L.estimate_noise(raw)
    panels = [("Raw", raw), (f"Kalman {SHORT[SHOW_KALMAN]}",
                             L.load_kalman(SHOWCASE, SHOW_KALMAN))]
    for key in ("cs", "gp"):
        panels.append((SHORT[key], BASELINES[key](raw, None, **baseline_params(key, sigma))))
    return panels


def panel_a(fig, cell, panels):
    scan_nm = L.SCAN_NM[SHOWCASE]
    raw = panels[0][1]
    lo, hi = np.percentile(raw, [1.0, 99.0])
    k_view = 3.0

    sub = cell.subgridspec(2, len(panels), hspace=0.13, wspace=0.07)
    for i, (title, image) in enumerate(panels):
        ax = fig.add_subplot(sub[0, i])
        ax.imshow(image, cmap="afmhot", vmin=lo, vmax=hi,
                  extent=[0, scan_nm, scan_nm, 0], aspect="equal",
                  interpolation="nearest")
        ax.set_xticks([]); ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_color(S.PANEL_EDGE); spine.set_linewidth(0.7)
        ax.set_title(title, fontsize=7.4, color=S.INK, pad=2.5)
        if i == 0:
            ax.set_ylabel("real space", fontsize=6.6, color=S.MUTED, labelpad=2)
            bar = 2.0
            ax.plot([scan_nm - 1.0 - bar, scan_nm - 1.0], [scan_nm - 0.9] * 2,
                    color="white", linewidth=2.2, solid_capstyle="butt")
            ax.text(scan_nm - 1.0 - bar / 2, scan_nm - 1.25, "2 nm", color="white",
                    fontsize=6.0, ha="center", va="bottom", weight="bold")

        mag, kx, ky = L.spectrum(image, scan_nm)
        axf = fig.add_subplot(sub[1, i])
        axf.imshow(mag, cmap="magma",
                   norm=LogNorm(vmin=max(np.percentile(mag, 40), 1e-4),
                                vmax=np.percentile(mag, 99.99)),
                   extent=[kx[0], kx[-1], ky[-1], ky[0]], aspect="equal",
                   interpolation="nearest")
        axf.set_xlim(-k_view, k_view); axf.set_ylim(-k_view, k_view)
        axf.set_xticks([]); axf.set_yticks([])
        for spine in axf.spines.values():
            spine.set_color(S.PANEL_EDGE); spine.set_linewidth(0.7)
        if i == 0:
            axf.set_ylabel("reciprocal\nspace", fontsize=6.6, color=S.MUTED,
                           labelpad=2, linespacing=1.2)
            axf.axvline(0.0, color=S.GREEN, linewidth=0.7, alpha=0.75)
            axf.text(0.20, -k_view * 0.72, "streak axis", color=S.GREEN,
                     fontsize=5.7, ha="left", va="center")
            for peak in L.find_reference_peaks(raw, scan_nm)[:2]:
                axf.plot([kx[peak[1]]], [ky[peak[0]]], "o", markersize=6.5,
                         markerfacecolor="none", markeredgecolor=S.BLUE,
                         markeredgewidth=0.9)


# ── panels b, c, d ────────────────────────────────────────────────────────────
def panel_b(ax, frame):
    """All six Kalman variants land in one cluster; the baselines do not."""
    ax.axhline(1.0, color=S.RULE, linewidth=0.8, zorder=1)
    ax.axvline(1.0, color=S.RULE, linewidth=0.8, zorder=1)

    kalman = [m for m in METHODS if m.startswith("M")]
    classical = [m for m in METHODS if not m.startswith("M")]

    for method in METHODS:
        block = frame[frame["method"] == method]
        ax.plot(block["peak_retention"], block["row_jump_suppression"], "o",
                color=COLOR[method], markersize=2.2, alpha=0.26, zorder=3)

    xs, ys = [], []
    for method in kalman:
        block = frame[frame["method"] == method]
        x, y = block["peak_retention"].mean(), block["row_jump_suppression"].mean()
        xs.append(x); ys.append(y)
        ax.plot([x], [y], "o", color=S.BLUE, markersize=5.4, zorder=5,
                markeredgecolor="white", markeredgewidth=0.8)
    ax.annotate("six Kalman variants",
                (float(np.mean(xs)), float(np.max(ys))),
                textcoords="offset points", xytext=(-4, 13), fontsize=6.4,
                color=S.BLUE, ha="center", zorder=6,
                arrowprops=dict(arrowstyle="-", color=S.BLUE, linewidth=0.7,
                                shrinkA=0, shrinkB=4))

    offsets = {"tv": (8, -3), "nlm": (-4, 9), "cs": (7, 4), "gp": (8, 1)}
    for method in classical:
        block = frame[frame["method"] == method]
        x, y = block["peak_retention"].mean(), block["row_jump_suppression"].mean()
        ax.plot([x], [y], "o", color=COLOR[method], markersize=6.0, zorder=5,
                markeredgecolor="white", markeredgewidth=0.9)
        ax.annotate(SHORT[method], (x, y), textcoords="offset points",
                    xytext=offsets[method], fontsize=6.4, color=COLOR[method],
                    zorder=6)

    S.style_axis(ax)
    ax.set_yscale("log")
    ax.set_xlim(0.55, 1.08)
    ax.set_xlabel("lattice peak amplitude kept")
    ax.set_ylabel("line-artifact suppression  (×)", labelpad=1.5)
    ax.text(0.575, ax.get_ylim()[1] * 0.55, "blurs the\nlattice away", fontsize=6.1,
            color=S.MUTED, linespacing=1.3)
    ax.text(0.79, 1.03, "does nothing", fontsize=6.1, color=S.MUTED, ha="left",
            va="bottom")


def panel_c(ax, frame):
    bands = [("row_jump_suppression", "line\nartifact"),
             ("hf_suppression", "high-$k$\nnoise"),
             ("background_suppression", "spectral\nbackground")]
    groups = [("Kalman", [m for m in METHODS if m.startswith("M")]),
              ("classical", [m for m in METHODS if not m.startswith("M")])]
    positions = np.arange(len(bands))
    width = 0.36
    for gi, (label, members) in enumerate(groups):
        values, lows, highs = [], [], []
        for key, _ in bands:
            block = frame[frame["method"].isin(members)][key]
            values.append(float(np.median(block)))
            lows.append(float(np.percentile(block, 25)))
            highs.append(float(np.percentile(block, 75)))
        x = positions + (gi - 0.5) * width
        color = S.BLUE if gi == 0 else S.MUTED
        ax.bar(x, values, width=width * 0.86, color=color, zorder=3, label=label)
        ax.vlines(x, lows, highs, color=S.INK, linewidth=0.9, zorder=4)
    ax.axhline(1.0, color=S.RULE, linewidth=0.9, zorder=2)
    S.style_axis(ax)
    ax.grid(axis="x", visible=False)
    ax.set_xticks(positions)
    ax.set_xticklabels([label for _, label in bands], fontsize=6.8)
    ax.set_ylabel("suppression  (×, median)", labelpad=1.5)
    ax.legend(fontsize=6.2, frameon=False, loc="upper right", handlelength=1.1,
              handletextpad=0.4, borderpad=0.15)


def panel_d(ax, frame):
    raw_rows = frame[frame["method"] == "raw"].set_index("image")
    names, measured, expected, colors = [], [], [], []
    for image in ("Si100-Ge-1", "Si111-1", "Si100-Ge-2", "Si100-Ge-3"):
        periods = eval(raw_rows.loc[image, "lattice_periods_nm"])
        measured.append(float(periods[0]))
        names.append(image)
        if image in LITERATURE_NM:
            expected.append(LITERATURE_NM[image][0])
            colors.append(S.GREEN)
        else:
            expected.append(np.nan)
            colors.append(S.VERMILLION)

    y = np.arange(len(names))[::-1]
    ax.barh(y, measured, height=0.5, color=colors, zorder=3)
    for yi, (value, want) in enumerate(zip(measured, expected)):
        pos = y[yi]
        if np.isfinite(want):
            ax.plot([want], [pos], marker="|", markersize=13, color=S.INK,
                    markeredgewidth=1.4, zorder=5)
            ax.text(want + 0.012, pos + 0.30, f"{want:.3f}", fontsize=5.9,
                    color=S.INK, ha="left", va="center")
        ax.text(0.012, pos, f"{value:.3f} nm", fontsize=6.2, color="white",
                ha="left", va="center", zorder=6)
    ax.axvspan(0.0, 0.0, color="none")
    S.style_axis(ax)
    ax.grid(axis="y", visible=False)
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=6.8)
    ax.set_xlim(0, 0.90)
    ax.set_xlabel("dominant lattice period (nm)")
    ax.set_ylim(-0.55, len(names) - 0.45)


# ── figure ────────────────────────────────────────────────────────────────────
def build():
    frame = pd.read_csv(CSV)
    panels = showcase_images()

    S.use_paper_style()
    fig = plt.figure(figsize=(7.09, 6.25))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.00, 0.62],
                          width_ratios=[1.06, 0.84, 1.00],
                          left=0.098, right=0.982, top=0.915, bottom=0.150,
                          hspace=0.30, wspace=0.44)

    panel_a(fig, gs[0, :], panels)
    panel_b(fig.add_subplot(gs[1, 0]), frame)
    panel_c(fig.add_subplot(gs[1, 1]), frame)
    panel_d(fig.add_subplot(gs[1, 2]), frame)

    S.panel_label(fig, 0.010, 0.958, "a",
                  f"{L.SURFACE[SHOWCASE]}, {L.SCAN_NM[SHOWCASE]:.0f} nm field, "
                  f"{L.BIAS_V[SHOWCASE]:+.2f} V")
    S.panel_label(fig, 0.010, 0.408, "b", "Lattice kept vs artifact removed")
    S.panel_label(fig, 0.386, 0.408, "c", "What is suppressed")
    S.panel_label(fig, 0.672, 0.408, "d", "Measured periodicity")

    fig.text(0.982, 0.072,
             "green: matches the accepted value for that surface     "
             "orange: no unambiguous assignment",
             fontsize=5.9, color=S.TEXT, ha="right", va="bottom")

    fig.text(0.5, 0.012,
             "Six real STM acquisitions, no ground truth and no retrace. Peaks are located in each raw "
             "image and followed through every reconstruction;\nsuppression is the raw / reconstructed "
             "ratio, so above 1 means removed. Baseline settings are the synthetic ones rescaled to each "
             "image's own noise.",
             fontsize=6.3, color=S.FOOTNOTE, ha="center", va="bottom", linespacing=1.45)

    png, pdf = S.save(fig, OUT / "figure_08_real_stm_lattice")
    print("wrote", png.name, "and", pdf.name)


if __name__ == "__main__":
    build()
