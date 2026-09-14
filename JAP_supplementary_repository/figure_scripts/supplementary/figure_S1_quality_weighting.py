"""Supplementary Figure S1 - observation-quality weighting.

Compares the implemented measurement weighting ``R_eff = R / q`` (manuscript
Eq. 8, ``spm_reconstruct/_base.py``) with the more aggressive ``R / q**2``
alternative: effective noise inflation and Kalman gain as functions of the
linewise quality ``q``.  Analytic; no data are read.

Writes figures/sources/figure_S1.pdf (vector master) and figures/sources/figure_S1.png.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "analysis"), str(ROOT / "figure_scripts"), str(ROOT / "figure_scripts" / "manuscript")]

import _compat  # noqa: E402,F401  (SciPy shim when SciPy is absent)
import figure_style as S  # noqa: E402
import figure_02_estimator_anatomy as original  # noqa: E402  (P_OVER_R of the Figure 2 illustration)

OUT = ROOT / "figures" / "sources"
OUT.mkdir(parents=True, exist_ok=True)

EXPONENT = 1          # R_eff = R / q**EXPONENT ; the code and Eq. (8) use 1


def quality_panel(ax, exponent=EXPONENT) -> None:
    """Panel b, parameterised by the exponent on the quality weight."""
    q = np.linspace(0.02, 1.0, 400)
    ratio = 1.0 / q ** exponent
    weight = q ** exponent
    gain = original.P_OVER_R * weight / (original.P_OVER_R * weight + 1.0)

    ax.axvspan(0.0, 0.25, color=S.GAP_FILL, zorder=0)
    ax.plot(q, ratio, color=S.PURPLE, linewidth=1.7, zorder=3)
    S.style_axis(ax)
    ax.set_yscale("log")
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0.8, 12000 if exponent > 1 else 120)
    ax.set_xticks([0.0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xlabel("observation quality  $q$")
    ax.set_ylabel(r"$R_{\mathrm{eff}}\,/\,R$", color=S.PURPLE, labelpad=1.5)
    ax.tick_params(axis="y", colors=S.PURPLE, labelcolor=S.PURPLE)
    ax.spines["left"].set_color(S.PURPLE)

    twin = ax.twinx()
    twin.plot(q, gain, color=S.FORWARD, linewidth=1.7, zorder=3)
    twin.set_ylim(0, 1.08)
    twin.set_yticks([0.0, 0.25, 0.5, 0.75, 1.0])
    twin.set_ylabel("Kalman gain  $K$", color=S.FORWARD, labelpad=2.5)
    twin.tick_params(axis="y", colors=S.FORWARD, labelcolor=S.FORWARD,
                     direction="out", width=0.9, length=3.2)
    twin.spines[["top", "left"]].set_visible(False)
    twin.spines["right"].set_color(S.FORWARD)
    twin.spines["right"].set_linewidth(0.9)
    twin.grid(False)

    ax.text(0.125, 1.55, "model-\ndriven", ha="center", va="bottom",
            fontsize=6.8, color=S.GAP_EDGE, linespacing=1.2)
    ax.text(0.98, 1.9, "measurement-driven", ha="right", va="bottom",
            fontsize=6.8, color=S.TEXT)
    label = (r"$R_{\mathrm{eff}} = R\,/\,q$" if exponent == 1
             else rf"$R_{{\mathrm{{eff}}}} = R\,/\,q^{{{exponent}}}$")
    ax.text(0.30, 42 if exponent == 1 else 4200, label, ha="left", va="center",
            fontsize=7.4, color=S.PURPLE)
    ax.text(0.98, 4.0 if exponent == 1 else 7.0,
            r"$K = P\,/\,(P + R_{\mathrm{eff}})$", ha="right", va="bottom",
            fontsize=6.9, color=S.FORWARD)


def build_comparison() -> None:
    S.use_paper_style()
    fig, axes = plt.subplots(1, 2, figsize=(5.2, 2.25))
    fig.subplots_adjust(left=0.105, right=0.885, top=0.845, bottom=0.215, wspace=0.72)
    quality_panel(axes[0], exponent=1)
    quality_panel(axes[1], exponent=2)
    S.panel_label(fig, 0.012, 0.925, "a", "  Implemented weighting:  R / q")
    S.panel_label(fig, 0.512, 0.925, "b", "  Sensitivity comparison:  R / q²")
    png, pdf = S.save(fig, OUT / "figure_S1")
    print("wrote", png.name, "and", pdf.name)


if __name__ == "__main__":
    build_comparison()
