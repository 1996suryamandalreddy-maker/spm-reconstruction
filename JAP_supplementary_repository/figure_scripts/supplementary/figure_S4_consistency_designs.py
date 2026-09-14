"""Supplementary figure - what the trace-retrace consistency metric measures.

Companion to ``diagnose_real_consistency.py``.  Panel a shows why comparing a
processed pass against an unprocessed one is not a consistency test; panels b
and c show what happens to the verdict when both passes are processed.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "analysis"), str(ROOT / "figure_scripts")]
import figure_style as S  # noqa: E402

CSV = ROOT / "results" / "real_data_validation" / "real_consistency_diagnosis.csv"
OUT = ROOT / "figures" / "sources"
OUT.mkdir(parents=True, exist_ok=True)

MODEL_LABEL = {"M01_S2_C0_G0_P1": "M01  control", "M07_S2_CT_G0_P1": "M07  method"}
MODEL_COLOR = {"M01_S2_C0_G0_P1": S.MUTED, "M07_S2_CT_G0_P1": S.BLUE}
METRICS = [("rmse", "RMSE"),
           ("sq_relative_error", "roughness $S_q$"),
           ("line_jump_log_error", "line jump"),
           ("texture_log_error", "texture")]


def panel_a(ax):
    S.blank_axis(ax)
    rows = [
        (0.72, "asymmetric comparison", S.VERMILLION,
         ("reconstruction", "raw retrace"), "artifact removed from one side only"),
        (0.26, "symmetric comparison", S.GREEN,
         ("reconstruction", "reconstruction"), "same operator applied to both"),
    ]
    for y, title, color, (left_label, right_label), note in rows:
        ax.text(0.0, y + 0.185, title, fontsize=7.6, weight="bold", color=color,
                ha="left", va="baseline")
        for i, (label, processed) in enumerate(((left_label, True),
                                                (right_label, right_label != "raw retrace"))):
            x = 0.02 + i * 0.545
            ax.add_patch(FancyBboxPatch(
                (x, y - 0.055), 0.38, 0.175,
                boxstyle="round,pad=0.006,rounding_size=0.02",
                facecolor=S.PANEL_FILL if processed else "white",
                edgecolor=color if processed else S.PANEL_EDGE,
                linewidth=1.0, zorder=2))
            ax.text(x + 0.19, y + 0.075, label, fontsize=7.0, ha="center",
                    va="center", color=S.INK, zorder=3)
            marks = np.linspace(x + 0.05, x + 0.33, 7)
            for mx in marks:
                if processed:
                    ax.plot([mx], [y + 0.012], marker="_", markersize=3.2,
                            color=color, zorder=3)
                else:
                    ax.plot([mx], [y + 0.012 + 0.018 * np.sin(mx * 90)], marker="_",
                            markersize=3.2, color=S.MUTED, zorder=3)
        ax.add_patch(FancyArrowPatch((0.415, y + 0.032), (0.545, y + 0.032),
                                     arrowstyle="<|-|>", mutation_scale=6,
                                     linewidth=1.0, color=color, zorder=4))
        ax.text(0.5, y - 0.095, note, fontsize=6.4, color=S.TEXT, ha="center",
                va="top")


def panel_b(ax, frame):
    ax.axhline(0.0, color=S.RULE, linewidth=0.9, zorder=2)
    for model, color in MODEL_COLOR.items():
        block = frame[frame["model"] == model].sort_values("improve_sym_rmse")
        x = np.arange(len(block))
        offset = -0.16 if model.startswith("M01") else 0.16
        for xi, (asym, sym) in zip(x + offset,
                                   zip(block["improve_asym_rmse"], block["improve_sym_rmse"])):
            ax.plot([xi, xi], [asym, sym], color=color, linewidth=0.9, alpha=0.55,
                    zorder=3)
        ax.plot(x + offset, block["improve_asym_rmse"], "o", color=color,
                markersize=3.0, markerfacecolor="white", markeredgewidth=1.0,
                zorder=4, label=f"{MODEL_LABEL[model]}, vs raw pass")
        ax.plot(x + offset, block["improve_sym_rmse"], "o", color=color,
                markersize=3.8, zorder=5, label=f"{MODEL_LABEL[model]}, vs reconstruction")
    S.style_axis(ax)
    ax.grid(axis="x", visible=False)
    ax.set_xticks([])
    ax.set_xlabel("the 11 paired acquisitions")
    ax.set_ylabel("ΔRMSE against the\nopposite pass (%)", labelpad=1.5)
    ax.legend(fontsize=5.9, frameon=False, loc="upper left", handlelength=1.1,
              handletextpad=0.4, labelspacing=0.3, borderpad=0.15)


def panel_c(ax, frame):
    positions = np.arange(len(METRICS))
    width = 0.34
    for i, (model, color) in enumerate(MODEL_COLOR.items()):
        block = frame[frame["model"] == model]
        asym = [block[f"improve_asym_{k}"].mean() for k, _ in METRICS]
        sym = [block[f"improve_sym_{k}"].mean() for k, _ in METRICS]
        x = positions + (i - 0.5) * width
        ax.barh(x, np.clip(asym, -200, None), height=width * 0.44, color=color,
                alpha=0.35, zorder=3)
        ax.barh(x + width * 0.46, np.clip(sym, -200, None), height=width * 0.44,
                color=color, zorder=3)
    ax.axvline(0.0, color=S.RULE, linewidth=0.9, zorder=2)
    S.style_axis(ax)
    ax.grid(axis="y", visible=False)
    ax.set_yticks(positions)
    ax.set_yticklabels([label for _, label in METRICS], fontsize=7.2)
    ax.set_ylim(-1.15, len(METRICS) - 0.45)
    ax.set_xlim(-215, 75)
    ax.set_xlabel("mean change (%)")
    ax.text(-208, -0.62, "pale = vs raw pass\nsolid = vs reconstruction\nbars clipped at −200 %",
            fontsize=6.0, color=S.TEXT, va="bottom", linespacing=1.35)


def build():
    frame = pd.read_csv(CSV)
    S.use_paper_style()
    fig = plt.figure(figsize=(7.09, 2.95))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.05, 1.0, 0.95],
                          left=0.030, right=0.965, top=0.845, bottom=0.215,
                          wspace=0.42)

    panel_a(fig.add_subplot(gs[0, 0]))
    panel_b(fig.add_subplot(gs[0, 1]), frame)
    panel_c(fig.add_subplot(gs[0, 2]), frame)

    S.panel_label(fig, 0.010, 0.925, "a", "What is being compared")
    S.panel_label(fig, 0.372, 0.925, "b", "Per acquisition")
    S.panel_label(fig, 0.700, 0.925, "c", "By metric")

    fig.text(0.5, 0.010,
             "Positive is better. This pipeline applies no sub-pixel registration and no border "
             "mask, so the absolute values differ from\nresults/real_data_validation/ — read the "
             "contrast between the two comparisons, not the level.",
             fontsize=6.2, color=S.FOOTNOTE, ha="center", va="bottom", linespacing=1.45)

    png, pdf = S.save(fig, OUT / "figure_S4")
    print("wrote", png.name, "and", pdf.name)


if __name__ == "__main__":
    build()
