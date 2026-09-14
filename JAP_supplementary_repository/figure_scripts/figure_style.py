"""Shared publication style for the paper figures.

Every figure in the set imports from here so that typography, palette and
panel-label conventions are identical across Figures 1-6.  The values match
``make_model_family_radar_publication.py`` (the reference figure).
"""

from __future__ import annotations

import matplotlib as mpl
from pathlib import Path

import matplotlib.pyplot as plt


# ── Typography ────────────────────────────────────────────────────────────────
# DejaVu Sans is matplotlib's bundled sans face: it renders identically on every
# machine and embeds cleanly as a Type-42 font in the PDF.
RC = {
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.titlesize": 10.0,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "legend.fontsize": 7.5,
    "axes.linewidth": 1.0,
    "lines.linewidth": 1.55,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "savefig.dpi": 600,
}


def use_paper_style() -> None:
    mpl.rcParams.update(RC)


# ── Palette (Okabe-Ito, colour-vision-deficiency safe) ────────────────────────
INK = "#162B3A"          # headings and panel letters
TEXT = "#37454E"         # subtitles and annotation text
MUTED = "#58636B"        # secondary tick labels
FOOTNOTE = "#3C464D"

BLUE = "#0072B2"
ORANGE = "#E69F00"
GREEN = "#009E73"
PINK = "#CC79A7"
VERMILLION = "#D55E00"
PURPLE = "#6F4C9B"

GRID = "#CDD5DA"
GRID_LIGHT = "#D8DEE2"
RULE = "#3E4A52"
PANEL_FILL = "#F4F6F8"
PANEL_EDGE = "#C3CDD4"

# Semantic roles used by more than one figure.
FORWARD = VERMILLION     # forward / causal Kalman quantities
SMOOTH = BLUE            # RTS-smoothed quantities
GAP_FILL = "#F7DCDC"     # crash-gap shading
GAP_EDGE = "#C0392B"
FLAG_FILL = "#FBEBC8"    # single-line dropout shading

FAMILY_COLORS = {
    "S2-C0-G0": BLUE,
    "S2-CT-G0": ORANGE,
    "S2-CT-GC": GREEN,
    "S6-C0-G0": PINK,
    "S6-CT-G0": VERMILLION,
    "S6-CT-GC": PURPLE,
}


# ── Shared drawing helpers ────────────────────────────────────────────────────
def panel_label(fig, x, y, letter, title=None, letter_size=10.5, title_size=9.2):
    """Nature-style panel label: bold lower-case letter, then an optional title."""
    fig.text(x, y, letter, weight="bold", fontsize=letter_size,
             color=INK, ha="left", va="baseline")
    if title:
        fig.text(x + 0.023, y, title, weight="bold", fontsize=title_size,
                 color=INK, ha="left", va="baseline")


def style_axis(ax, grid=True):
    ax.spines[["top", "right"]].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(RULE)
        ax.spines[side].set_linewidth(0.9)
    ax.tick_params(direction="out", width=0.9, length=3.2, colors=TEXT,
                   labelcolor=TEXT)
    if grid:
        ax.grid(True, color=GRID, linewidth=0.55, alpha=0.8)
    ax.set_axisbelow(True)


def blank_axis(ax):
    """Turn an axes into a bare drawing canvas in 0-1 coordinates."""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    return ax


def save(fig, stem):
    """Write the vector PDF and a 600 dpi PNG render side by side at ``stem``.

    Figure scripts pass a stem under ``figures/sources/``; the images embedded
    in the submitted documents live in ``figures/manuscript/`` and
    ``figures/supplementary/`` and are never overwritten by a rerun.
    """
    stem = Path(stem)
    stem.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(stem.with_suffix(".png"), dpi=600, facecolor="white")
    fig.savefig(stem.with_suffix(".pdf"), facecolor="white")
    plt.close(fig)
    return stem.with_suffix(".png"), stem.with_suffix(".pdf")
