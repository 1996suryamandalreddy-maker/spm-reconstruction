"""Figure 7 - coupled instrument and sample twins.

In the manuscript this figure is still a bordered Word table, which will not
survive typesetting and does not match the other six panels.  This draws it in
the shared house style: the three orthogonal development directions of Section
4.1 across the top, each with a small vignette of the physics it adds, and the
combined posterior of Eq. (26) beneath, factor by factor.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "analysis"), str(ROOT / "figure_scripts")]
import figure_style as S  # noqa: E402

OUT = ROOT / "figures" / "sources"
OUT.mkdir(parents=True, exist_ok=True)

COLUMNS = [
    dict(color=S.BLUE, tag="a",
         title="Observation model",
         subtitle="what the microscope measures",
         equation=r"$y_k = h(x_k,\, a_k,\, u_k;\, \theta_h) + v_k$",
         reduces=r"reduces to $y = \mathbf{C}\mathbf{z}$ today",
         items=["finite tip geometry", "feedback lag", "scanner nonlinearity"]),
    dict(color=S.ORANGE, tag="b",
         title="Instrument twin",
         subtitle="how the microscope evolves",
         equation=r"$a_{k+1} = g(a_k,\, u_k;\, \theta_a) + \eta_k$",
         reduces=r"priors: $\theta_i \sim p(\theta \mid \phi)$",
         items=["drift and creep", "tip condition", "detector calibration"]),
    dict(color=S.GREEN, tag="c",
         title="Sample twin",
         subtitle="which sample states are plausible",
         equation=r"$x_{k+1} \sim p(x_{k+1} \mid x_k,\, \mathcal{M},\, \theta_\mathcal{M})$",
         reduces=r"reduces to $\mathbf{Q}$ today",
         items=["terraces and steps", "domain structure", "atomic lattice"]),
]


# ── vignettes ─────────────────────────────────────────────────────────────────
def vignette_observation(ax, x0, y0, w, h, color):
    """A finite tip tracing a surface: the measured profile is not the surface."""
    xs = np.linspace(0, 1, 220)
    surface = (0.22 + 0.46 * np.exp(-((xs - 0.30) / 0.022) ** 2)
               + 0.30 * np.exp(-((xs - 0.66) / 0.055) ** 2))
    measured = np.maximum.reduce([
        np.roll(surface, s) - abs(s) * 0.016 for s in range(-22, 23)])
    ax.plot(x0 + xs * w, y0 + surface * h, color=S.MUTED, linewidth=1.0, zorder=3)
    ax.plot(x0 + xs * w, y0 + measured * h, color=color, linewidth=1.3, zorder=4)
    tip_x = 0.47
    tip = np.array([[tip_x, np.interp(tip_x, xs, measured)],
                    [tip_x - 0.075, np.interp(tip_x, xs, measured) + 0.36],
                    [tip_x + 0.075, np.interp(tip_x, xs, measured) + 0.36]])
    ax.add_patch(Polygon(np.column_stack([x0 + tip[:, 0] * w, y0 + tip[:, 1] * h]),
                         closed=True, facecolor=color, alpha=0.30,
                         edgecolor=color, linewidth=0.8, zorder=5))
    ax.text(x0 + w, y0 + 0.02 * h, "measured", color=color, fontsize=5.8,
            ha="right", va="bottom")
    ax.text(x0, y0 + 0.02 * h, "true", color=S.MUTED, fontsize=5.8,
            ha="left", va="bottom")


def vignette_instrument(ax, x0, y0, w, h, color):
    """Fleet -> instrument -> session: nested priors narrowing."""
    labels = ["fleet  φ", "instrument  θᵢ", "session  a"]
    widths = [1.0, 0.70, 0.42]
    for i, (label, frac) in enumerate(zip(labels, widths)):
        y = y0 + h * (0.72 - 0.30 * i)
        ax.add_patch(FancyBboxPatch(
            (x0 + w * (1 - frac) / 2, y), w * frac, h * 0.20,
            boxstyle="round,pad=0.0,rounding_size=0.012",
            facecolor=color, alpha=0.16 + 0.20 * i, edgecolor=color,
            linewidth=0.8, zorder=3))
        ax.text(x0 + w / 2, y + h * 0.10, label, ha="center", va="center",
                fontsize=5.9, color=S.INK, zorder=4)
        if i < 2:
            ax.add_patch(FancyArrowPatch(
                (x0 + w / 2, y - h * 0.005), (x0 + w / 2, y - h * 0.095),
                arrowstyle="-|>", mutation_scale=5, linewidth=0.8,
                color=color, zorder=4))


def vignette_sample(ax, x0, y0, w, h, color):
    """Two candidate priors over the same latent surface."""
    xs = np.linspace(0, 1, 200)
    terrace = np.floor(xs * 3.0) / 3.0 * 0.62 + 0.16
    smooth = 0.16 + 0.62 * xs ** 1.4 * 0.9
    ax.plot(x0 + xs * w, y0 + terrace * h, color=color, linewidth=1.4, zorder=4)
    ax.plot(x0 + xs * w, y0 + smooth * h, color=S.MUTED, linewidth=1.0,
            linestyle="--", zorder=3)
    ax.text(x0 + w * 0.02, y0 + h * 0.93, "terraced prior", color=color,
            fontsize=5.8, ha="left", va="top")
    ax.text(x0 + w * 0.98, y0 + h * 0.06, "generic smoothness", color=S.MUTED,
            fontsize=5.8, ha="right", va="bottom")


VIGNETTES = [vignette_observation, vignette_instrument, vignette_sample]


# ── figure ────────────────────────────────────────────────────────────────────
def build():
    S.use_paper_style()
    fig = plt.figure(figsize=(7.09, 3.75))
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    S.blank_axis(ax)

    left, right = 0.030, 0.970
    gap = 0.024
    width = (right - left - 2 * gap) / 3.0
    top, box_h = 0.945, 0.600

    for i, spec in enumerate(COLUMNS):
        x0 = left + i * (width + gap)
        color = spec["color"]

        ax.add_patch(FancyBboxPatch(
            (x0, top - box_h), width, box_h,
            boxstyle="round,pad=0.004,rounding_size=0.014",
            facecolor=S.PANEL_FILL, edgecolor=S.PANEL_EDGE, linewidth=0.8,
            zorder=1))
        ax.add_patch(FancyBboxPatch(
            (x0, top - 0.028), width, 0.028,
            boxstyle="square,pad=0.0", facecolor=color, edgecolor="none",
            zorder=2))

        ax.text(x0 + 0.014, top - 0.062, spec["tag"], fontsize=9.5, weight="bold",
                color=color, ha="left", va="top", zorder=4)
        ax.text(x0 + 0.040, top - 0.060, spec["title"], fontsize=8.6, weight="bold",
                color=S.INK, ha="left", va="top", zorder=4)
        ax.text(x0 + 0.040, top - 0.098, spec["subtitle"], fontsize=6.9,
                color=S.MUTED, ha="left", va="top", zorder=4)

        ax.text(x0 + width / 2, top - 0.150, spec["equation"], fontsize=8.0,
                color=S.INK, ha="center", va="top", zorder=4)

        VIGNETTES[i](ax, x0 + 0.022, top - 0.400, width - 0.044, 0.185, color)

        for j, item in enumerate(spec["items"]):
            y = top - 0.436 - j * 0.038
            ax.plot([x0 + 0.030], [y + 0.010], marker="o", markersize=1.9,
                    color=color, zorder=4)
            ax.text(x0 + 0.044, y, item, fontsize=6.7, color=S.TEXT,
                    ha="left", va="baseline", zorder=4)

        ax.text(x0 + width / 2, top - box_h + 0.020, spec["reduces"], fontsize=6.4,
                color=color, ha="center", va="bottom", zorder=4,
                style="italic")

        ax.add_patch(FancyArrowPatch(
            (x0 + width / 2, top - box_h - 0.008),
            (x0 + width / 2, top - box_h - 0.062),
            arrowstyle="-|>", mutation_scale=7, linewidth=1.2, color=color,
            zorder=3))

    band_top = top - box_h - 0.070
    band_h = 0.225
    ax.add_patch(FancyBboxPatch(
        (left, band_top - band_h), right - left, band_h,
        boxstyle="round,pad=0.004,rounding_size=0.014",
        facecolor="white", edgecolor=S.PURPLE, linewidth=1.1, zorder=2))

    ax.text(0.5, band_top - 0.035,
            "Bayesian reconstruction:  "
            r"$p(x, a, \theta \mid y) \;\propto\; "
            r"p(y \mid x, a, \theta_h)\;\; p(x \mid \mathcal{M}, \theta_\mathcal{M})"
            r"\;\; p(a, \theta_a \mid \mathrm{instrument/fleet})$",
            fontsize=8.4, color=S.INK, ha="center", va="top", zorder=4)

    for x, label, color in ((0.487, "likelihood\n(instrument)", S.BLUE),
                            (0.663, "sample prior", S.GREEN),
                            (0.845, "instrument and\nfleet prior", S.ORANGE)):
        ax.plot([x, x], [band_top - 0.062, band_top - 0.082], color=color,
                linewidth=0.9, zorder=4)
        ax.text(x, band_top - 0.090, label, fontsize=6.2, color=color,
                ha="center", va="top", linespacing=1.3, zorder=4)

    ax.text(0.5, band_top - band_h + 0.016,
            "The present Kalman/RTS implementation is the lowest-order member of this family: a linear\n"
            "observation operator, no persistent instrument state, and a generic smoothness prior.",
            fontsize=6.2, color=S.FOOTNOTE, ha="center", va="bottom", zorder=4,
            linespacing=1.4)

    png, pdf = S.save(fig, OUT / "figure_S8")
    print("wrote", png.name, "and", pdf.name)


if __name__ == "__main__":
    build()
