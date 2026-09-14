"""Figure 4 - paired effects of reconstruction components.

Rebuilt for publication. The earlier version carried explanatory boxes,
rhetorical questions and per-effect numeric annotations inside the figure; all
of that now lives in the caption and in Section 3.2 of the manuscript. What
remains here is only what a reader needs to decode the graphic: panel letters,
category labels, axis labels with units, tick values, and a legend.

Everything is drawn from ``results/factorial_ablation/factorial_effect_sizes.csv``, the
frozen paired-contrast archive (120 synthetic cases x 12 implemented variants x
2 recorded stages).  Nothing is estimated from a previous image.

The composed figure and the individual panels are rendered at the same physical
size, so typography, line weights and marker sizes are identical whether a
panel is read in the assembled figure or lifted out as a component.

Entry points
------------
``build(outdir, partsdir, datadir)``   composed figure + components + plot data
``draw_pooled`` / ``draw_stratified`` / ``draw_legend``   individual panels
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, NullLocator

ROOT = Path(__file__).resolve().parents[2]
EFFECTS_CSV = ROOT / "results" / "factorial_ablation" / "factorial_effect_sizes.csv"

# Contrast order, top to bottom.  Each is one component changed with the other
# axes held fixed; RTS smoothing is a stage contrast rather than an S/C/G/P axis.
EFFECT_ORDER = ["confidence", "state", "coupling", "dual_pass", "smoother"]
EFFECT_LABEL = {
    "confidence": "Quality weighting",
    "state": "Higher-order state",
    "coupling": "Lateral regularization",
    "dual_pass": "Pass fusion",
    "smoother": "RTS smoothing",
}
# Okabe-Ito, colour-vision-deficiency safe; identical to the other figures.
EFFECT_COLOR = {
    "confidence": "#E69F00",
    "state": "#CC79A7",
    "coupling": "#009E73",
    "dual_pass": "#0072B2",
    "smoother": "#6F4C9B",
}

ARTIFACT_ORDER = ["clean", "drift", "tip_change", "oscillation", "crash", "combined"]
ARTIFACT_LABEL = {"clean": "Clean", "drift": "Drift", "tip_change": "Tip change",
                  "oscillation": "Oscillation", "crash": "Crash", "combined": "Combined"}
SURFACE_ORDER = ["sinusoidal", "step_terrace", "rough"]
SURFACE_LABEL = {"sinusoidal": "Sinusoidal", "step_terrace": "Step terrace",
                 "rough": "Rough"}

# Linear within +/-LINTHRESH per cent, logarithmic outside: the pass-fusion
# effect is two orders of magnitude larger than the others and a purely linear
# axis would compress every remaining contrast into the origin.
LINTHRESH = 5.0
TICKS = [-100, -30, -10, 0, 10, 30]
# Narrow panels drop the -30 tick, which would otherwise collide with -100.
TICKS_NARROW = [-100, -10, 0, 10]

RC = {
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.labelsize": 8.5,
    "axes.titlesize": 8.5,
    "xtick.labelsize": 8.0,
    "ytick.labelsize": 8.5,
    "legend.fontsize": 8.0,
    "axes.linewidth": 0.8,
    "xtick.major.width": 0.8,
    "ytick.major.width": 0.8,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "svg.fonttype": "none",
    "savefig.dpi": 600,
}

INK = "#1A1A1A"
RULE = "#4D4D4D"
GRID = "#DCDCDC"

BAR_LW = 1.4
MARKER = 4.2
GROUP_PITCH = 0.155          # vertical offset between effects inside one group


def load_effects(path=EFFECTS_CSV):
    frame = pd.read_csv(path)
    return frame[frame["metric"] == "rmse"].copy()


# ── axis furniture ────────────────────────────────────────────────────────────
def _style(ax, xlim, ticks=None):
    ax.set_xscale("symlog", linthresh=LINTHRESH, linscale=0.9)
    ax.set_xlim(*xlim)
    ticks = TICKS if ticks is None else ticks
    visible = [t for t in ticks if xlim[0] <= t <= xlim[1]]
    ax.xaxis.set_major_locator(FixedLocator(visible))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xticklabels([f"{t:g}" for t in visible])
    ax.axvline(0.0, color=RULE, linewidth=0.8, zorder=2)
    ax.grid(axis="x", color=GRID, linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(RULE)
    ax.tick_params(direction="out", length=3.0, colors=RULE, labelcolor=INK)
    ax.set_xlabel("RMSE improvement (%)")


def _interval(ax, y, row, color):
    ax.plot([row.ci_low, row.ci_high], [y, y], color=color, linewidth=BAR_LW,
            solid_capstyle="butt", zorder=3)
    for end in (row.ci_low, row.ci_high):
        ax.plot([end, end], [y - 0.045, y + 0.045], color=color,
                linewidth=BAR_LW * 0.8, zorder=3)
    ax.plot([row["mean"]], [y], "o", color=color, markersize=MARKER,
            markeredgecolor="white", markeredgewidth=0.7, zorder=4)


def draw_pooled(ax, frame, xlim=(-220, 34), ticks=None):
    """Panel A - one interval per contrast, pooled over the whole benchmark."""
    block = frame[frame["stratum"] == "overall"]
    for index, effect in enumerate(EFFECT_ORDER):
        row = block[block["effect"] == effect].iloc[0]
        _interval(ax, len(EFFECT_ORDER) - 1 - index, row, EFFECT_COLOR[effect])
    ax.set_yticks(range(len(EFFECT_ORDER)))
    ax.set_yticklabels([EFFECT_LABEL[e] for e in reversed(EFFECT_ORDER)])
    ax.set_ylim(-0.6, len(EFFECT_ORDER) - 0.4)
    _style(ax, xlim, ticks)


def draw_stratified(ax, frame, stratum, order, labels, xlim=(-220, 34), ticks=None):
    """Panels B and C - the same five contrasts within each stratum."""
    block = frame[frame["stratum"] == stratum]
    n_eff = len(EFFECT_ORDER)
    centres = []
    for group_index, level in enumerate(order):
        centre = len(order) - 1 - group_index
        centres.append(centre)
        for effect_index, effect in enumerate(EFFECT_ORDER):
            match = block[(block["level"] == level) & (block["effect"] == effect)]
            if match.empty:
                continue
            offset = (n_eff - 1) / 2.0 - effect_index
            _interval(ax, centre + offset * GROUP_PITCH, match.iloc[0],
                      EFFECT_COLOR[effect])
        if group_index < len(order) - 1:
            ax.axhline(centre - 0.5, color=GRID, linewidth=0.6, zorder=1)
    ax.set_yticks(centres)
    ax.set_yticklabels([labels[level] for level in order])
    ax.set_ylim(-0.62, len(order) - 0.38)
    _style(ax, xlim, ticks)


def draw_legend(ax, ncol=5):
    ax.axis("off")
    handles = [Line2D([], [], color=EFFECT_COLOR[e], marker="o", linewidth=BAR_LW,
                      markersize=MARKER, markeredgecolor="white",
                      markeredgewidth=0.7, label=EFFECT_LABEL[e])
               for e in EFFECT_ORDER]
    ax.legend(handles=handles, ncol=ncol, loc="center", frameon=False,
              handlelength=1.6, handletextpad=0.5, columnspacing=1.6,
              borderpad=0.0)


# ── output ────────────────────────────────────────────────────────────────────
# Two-column manuscript width, within the 6.69 in AIP limit. Panel a sits above
# panel c on the left and panel b fills the right column, which is the
# arrangement used in the submitted manuscript.
FIG_W, FIG_H = 6.69, 3.93
# Panel rectangles in figure fractions: [left, bottom, width, height].
RECTS = {
    "A": [0.215, 0.585, 0.240, 0.340],
    "B": [0.615, 0.235, 0.330, 0.690],
    "C": [0.215, 0.235, 0.240, 0.245],
    "legend": [0.020, 0.020, 0.960, 0.105],
}
# Panel letters sit clear of the category labels, at the left of each block.
LETTER_X = {"A": 0.012, "B": 0.470, "C": 0.012}
# The taller single-column arrangement, kept so the earlier composition can be
# reproduced from the same code.
FIG_W_TALL, FIG_H_TALL = 7.09, 5.05
RECTS_TALL = {
    "A": [0.205, 0.590, 0.258, 0.350],
    "B": [0.628, 0.185, 0.352, 0.755],
    "C": [0.205, 0.185, 0.258, 0.265],
    "legend": [0.030, 0.020, 0.940, 0.070],
}


def _panel_size(key):
    _l, _b, w, h = RECTS[key]
    return FIG_W * w, FIG_H * h


def build(outdir, partsdir=None, datadir=None, stem="figure_04"):
    """Compose the figure and, optionally, export panels and plot data."""
    frame = load_effects()
    plt.rcParams.update(RC)

    fig = plt.figure(figsize=(FIG_W, FIG_H))
    ax_a = fig.add_axes(RECTS["A"])
    ax_b = fig.add_axes(RECTS["B"])
    ax_c = fig.add_axes(RECTS["C"])
    ax_l = fig.add_axes(RECTS["legend"])

    draw_pooled(ax_a, frame, ticks=TICKS_NARROW)
    draw_stratified(ax_b, frame, "artifact_type", ARTIFACT_ORDER, ARTIFACT_LABEL)
    draw_stratified(ax_c, frame, "surface_type", SURFACE_ORDER, SURFACE_LABEL,
                    ticks=TICKS_NARROW)
    # Three columns: five entries in one row overflow the two-column width
    # and the last label is clipped at the canvas edge.
    draw_legend(ax_l, ncol=3)

    for key, _ax in (("A", ax_a), ("B", ax_b), ("C", ax_c)):
        top = RECTS[key][1] + RECTS[key][3]
        fig.text(LETTER_X[key], top + 0.060, key.lower(), fontsize=11,
                 weight="bold", color=INK, ha="left", va="top")

    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    written = []
    for suffix in ("pdf", "svg"):                     # composed figure: vector only
        path = outdir / f"{stem}.{suffix}"
        fig.savefig(path, facecolor="white")
        written.append(path)
    plt.close(fig)

    if partsdir is not None:
        written += _export_components(frame, Path(partsdir))
    if datadir is not None:
        Path(datadir).mkdir(parents=True, exist_ok=True)
        target = Path(datadir) / "figure04_effects.csv"
        frame.to_csv(target, index=False)
        written.append(target)
    return written


def _export_components(frame, partsdir):
    """Each panel alone, at exactly the size it occupies in the composed figure."""
    partsdir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(RC)
    written = []

    jobs = [
        ("04_A", "A", lambda ax: draw_pooled(ax, frame, ticks=TICKS_NARROW)),
        ("04_B", "B", lambda ax: draw_stratified(ax, frame, "artifact_type",
                                                 ARTIFACT_ORDER, ARTIFACT_LABEL)),
        ("04_C", "C", lambda ax: draw_stratified(ax, frame, "surface_type",
                                                 SURFACE_ORDER, SURFACE_LABEL,
                                                 ticks=TICKS_NARROW)),
    ]
    for name, key, draw in jobs:
        width, height = _panel_size(key)
        # Reserve the same margins the composed figure gives each panel.
        fig = plt.figure(figsize=(width / 0.62, height / 0.74))
        ax = fig.add_axes([0.375, 0.22, 0.605, 0.74])
        draw(ax)
        for suffix in ("png",):                        # panels: raster components for the deck
            path = partsdir / f"{name}.{suffix}"
            fig.savefig(path, facecolor="white")
            written.append(path)
        plt.close(fig)

    fig = plt.figure(figsize=(FIG_W * RECTS["legend"][2], 0.42))
    ax = fig.add_axes([0, 0, 1, 1])
    draw_legend(ax)
    for suffix in ("png",):
        path = partsdir / f"04_legend.{suffix}"
        fig.savefig(path, facecolor="white")
        written.append(path)
    plt.close(fig)
    return written


if __name__ == "__main__":
    files = build(ROOT / "figures" / "sources",
                  ROOT / "figures" / "sources" / "components",
                  ROOT / "figures" / "sources" / "plot_data")
    for item in files:
        print(item.relative_to(ROOT))
