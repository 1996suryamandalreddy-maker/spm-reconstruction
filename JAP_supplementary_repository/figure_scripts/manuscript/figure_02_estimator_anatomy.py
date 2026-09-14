"""Figure 2 — acquisition-aware sequential inference.

a  State-space model of the scan: forward Kalman pass and RTS backward pass.
b  How the observation quality q reshapes the effective measurement variance
   and the Kalman gain.
c  A crash gap in the frozen demonstration case: the forward estimate runs
   open-loop, the backward pass constrains the gap from both sides.
d  Posterior standard deviation along the slow-scan direction, before and
   after smoothing.

Panels c and d are produced from ``figure_case_data.build_case()`` — the
repository's own generator, quality classifier, Kalman filter and RTS smoother.
Panels a and b are schematic.

Style is inherited from ``figure_style`` so that this figure matches the rest
of the set.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LogNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Ellipse, FancyArrowPatch, FancyBboxPatch, Rectangle

import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "figure_scripts")]
import figure_case_data as case_data  # noqa: E402
import figure_style as S  # noqa: E402

OUT = ROOT / "figures" / "sources"
OUT.mkdir(parents=True, exist_ok=True)

S.use_paper_style()

# Illustrative quality scores for the schematic in panel a.
SCHEMATIC_Q = [1.00, 0.95, 0.04, 0.03, 0.92]
NODE_LABELS = [r"k\!-\!1", r"k", r"k\!+\!1", r"k\!+\!2", r"k\!+\!3"]

# Panel b uses a fixed prior-to-noise ratio purely to give the gain a scale.
P_OVER_R = 4.0

# Height clip applied inside spm_reconstruct._base.kalman_forward.
STATE_CLIP_HI = 1.4


# ── Panel a — state-space model ───────────────────────────────────────────────
def panel_a(ax) -> None:
    S.blank_axis(ax)
    xs = np.linspace(0.105, 0.895, 5)
    y_state, y_obs, y_bar = 0.470, 0.255, 0.130
    half = (xs[1] + xs[2]) / 2, (xs[3] + xs[4]) / 2

    ax.add_patch(Rectangle((half[0], 0.045), half[1] - half[0], 0.615,
                           facecolor=S.GAP_FILL, edgecolor="none", zorder=0))
    ax.text((xs[2] + xs[3]) / 2, 0.690, "unreliable lines (crash gap)",
            ha="center", va="bottom", fontsize=7.2, color=S.GAP_EDGE)

    # The two inference passes.
    for y, colour, text, forward in (
        (0.945, S.FORWARD,
         "forward Kalman pass (Eqs. 10–15): causal estimate and innovation",
         True),
        (0.815, S.SMOOTH,
         "RTS backward pass (Eqs. 17–19): conditions on the complete scan",
         False),
    ):
        x0, x1 = (0.030, 0.970) if forward else (0.970, 0.030)
        ax.add_patch(FancyArrowPatch((x0, y), (x1, y), arrowstyle="-|>",
                                     mutation_scale=8, linewidth=1.2,
                                     color=colour, zorder=4))
        ax.text(0.5, y + 0.028, text, ha="center", va="bottom", fontsize=6.9,
                color=colour)

    corrupt = {2, 3}
    for index, (x, label, q) in enumerate(zip(xs, NODE_LABELS, SCHEMATIC_Q)):
        bad = index in corrupt
        ax.add_patch(Ellipse((x, y_state), 0.146, 0.124, facecolor="white",
                             edgecolor=S.INK, linewidth=1.0, zorder=3))
        ax.text(x, y_state, rf"$z({label})$", ha="center", va="center",
                fontsize=7.2, color=S.INK, zorder=4)

        ax.add_patch(FancyBboxPatch(
            (x - 0.055, y_obs - 0.038), 0.110, 0.076,
            boxstyle="round,pad=0.005,rounding_size=0.010",
            facecolor="white" if bad else S.PANEL_FILL,
            edgecolor=S.GAP_EDGE if bad else S.INK,
            linewidth=1.0, zorder=3))
        ax.text(x, y_obs, rf"$y({label})$", ha="center", va="center",
                fontsize=7.2, color=S.GAP_EDGE if bad else S.INK, zorder=4)

        ax.add_patch(FancyArrowPatch(
            (x, y_state - 0.062), (x, y_obs + 0.042), arrowstyle="-|>",
            mutation_scale=6, linewidth=1.3 if not bad else 0.9,
            linestyle="-" if not bad else (0, (2.0, 1.5)),
            color=S.INK if not bad else S.GAP_EDGE, zorder=3))

        ax.add_patch(Rectangle((x - 0.055, y_bar - 0.017), 0.110, 0.034,
                               facecolor="white", edgecolor=S.MUTED,
                               linewidth=0.7, zorder=3))
        ax.add_patch(Rectangle((x - 0.055, y_bar - 0.017), 0.110 * q, 0.034,
                               facecolor=S.ORANGE if not bad else S.GAP_EDGE,
                               edgecolor="none", zorder=4))
        ax.text(x, y_bar - 0.042, f"q = {q:.2f}", ha="center", va="top",
                fontsize=6.8, color=S.GAP_EDGE if bad else S.TEXT)

        if index < len(xs) - 1:
            ax.add_patch(FancyArrowPatch(
                (x + 0.068, y_state), (xs[index + 1] - 0.068, y_state),
                arrowstyle="-|>", mutation_scale=7, linewidth=1.5,
                color=S.INK, zorder=3))

    ax.add_patch(FancyArrowPatch((0.030, 0.008), (0.970, 0.008),
                                 arrowstyle="-|>", mutation_scale=8,
                                 linewidth=1.1, color=S.INK))
    ax.text(0.5, -0.055, "slow-scan line $k$  (acquisition time)", ha="center",
            va="top", fontsize=7.2, color=S.TEXT)


# ── Panel b — quality weighting ───────────────────────────────────────────────
def panel_b(ax) -> None:
    q = np.linspace(0.02, 1.0, 400)
    ratio = 1.0 / q
    gain = P_OVER_R * q / (P_OVER_R * q + 1.0)

    q_star = 1.0 / P_OVER_R          # R_eff = P, i.e. K = 1/2
    ax.axvspan(0.0, q_star, color=S.GAP_FILL, zorder=0)
    ax.plot(q, ratio, color=S.PURPLE, linewidth=1.7, zorder=3)
    S.style_axis(ax)
    ax.set_yscale("log")
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0.85, 200)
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

    ax.axvline(q_star, color=S.GAP_EDGE, linewidth=0.8, ls=(0, (2.2, 1.6)),
               zorder=2)
    ax.text(q_star / 2, 0.98, "model-\ndriven", ha="center", va="bottom",
            fontsize=6.8, color=S.GAP_EDGE, linespacing=1.2)
    ax.text(0.98, 0.98, "measurement-driven", ha="right", va="bottom",
            fontsize=6.8, color=S.TEXT)
    ax.text(q_star + 0.02, 150, r"$q^{*} = R/P$" "\n" r"($R_{\mathrm{eff}} = P$, $K = \frac{1}{2}$)",
            ha="left", va="top", fontsize=6.6, color=S.GAP_EDGE,
            linespacing=1.35)
    ax.text(0.50, 7.5, r"$R_{\mathrm{eff}} = R\,/\,q$   (Eq. 8)", ha="left",
            va="center", fontsize=7.4, color=S.PURPLE)
    ax.text(0.98, 2.4, r"$K = P\,/\,(P + R_{\mathrm{eff}})$, here $P/R = 4$",
            ha="right", va="bottom", fontsize=6.8, color=S.FORWARD)


# ── Panels c and d — the frozen demonstration case ────────────────────────────
def _representative_column(case, span) -> int:
    """Column whose in-gap error is closest to the median across the image."""
    start, stop = span
    error = np.sqrt(((case["s6_smooth"][start:stop + 1]
                      - case["truth"][start:stop + 1]) ** 2).mean(axis=0))
    return int(np.argsort(error)[len(error) // 2])


def panel_c(ax, case, span, column) -> None:
    nm = case_data._to_nm
    start, stop = span
    window = slice(start - 30, stop + 24)
    lines = np.arange(case["truth"].shape[0])[window]

    truth = nm(case["truth"][window, column])
    observed = nm(case["observed"][window, column])
    forward = nm(case["s6_fwd"][window, column])
    smooth6 = nm(case["s6_smooth"][window, column])
    smooth2 = nm(case["s2_smooth"][window, column])
    sigma_f = case["s6_sigma_fwd"][window, column] * case_data.Z_RANGE_NM
    sigma_s = case["s2_sigma_smooth"][window, column] * case_data.Z_RANGE_NM

    ax.axvspan(start - 0.5, stop + 0.5, color=S.GAP_FILL, zorder=0)
    ax.fill_between(lines, forward - sigma_f, forward + sigma_f,
                    color=S.FORWARD, alpha=0.14, linewidth=0, zorder=1)
    ax.fill_between(lines, smooth2 - sigma_s, smooth2 + sigma_s,
                    color=S.SMOOTH, alpha=0.22, linewidth=0, zorder=2)

    ax.plot(lines, observed, ls="none", marker="o", markersize=1.7,
            color=S.MUTED, alpha=0.7, zorder=3)
    ax.plot(lines, truth, color=S.INK, linewidth=1.2, zorder=5)
    ax.plot(lines, forward, color=S.FORWARD, linewidth=1.3,
            ls=(0, (3.4, 1.8)), zorder=4)
    ax.plot(lines, smooth6, color=S.GREEN, linewidth=1.3, ls=(0, (1.2, 1.3)),
            zorder=5)
    ax.plot(lines, smooth2, color=S.SMOOTH, linewidth=1.5, zorder=6)

    S.style_axis(ax)
    ax.set_xlim(lines[0], lines[-1])
    ax.set_ylim(-2.15, 2.45)
    ax.set_yticks([-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5])
    ax.set_xlabel("slow-scan line  $k$")
    ax.set_ylabel("height (nm)", labelpad=1.5)

    ax.text((start + stop) / 2, 2.38, "crash gap,  $q \\to 0$", ha="center",
            va="top", fontsize=6.8, color=S.GAP_EDGE)
    ax.axhline(nm(STATE_CLIP_HI), color=S.MUTED, linewidth=0.7,
               ls=(0, (1.4, 1.6)), zorder=3)
    ax.text(lines[-1], nm(STATE_CLIP_HI) + 0.06, "hard state bound", ha="right",
            va="bottom", fontsize=6.3, color=S.MUTED)
    ax.text(stop + 1.5, 1.62, "runs open-loop,\nthen saturates",
            fontsize=6.6, color=S.FORWARD, ha="left", va="top",
            linespacing=1.25)
    ax.text(lines[0] + 1.0, -1.62, "backward pass constrains\nthe gap from both sides",
            fontsize=6.6, color=S.SMOOTH, ha="left", va="center",
            linespacing=1.25)

    handles = [
        Line2D([0], [0], ls="none", marker="o", markersize=2.4, color=S.MUTED,
               label="observation $y(k)$"),
        Line2D([0], [0], color=S.INK, lw=1.2, label="true surface"),
        Line2D([0], [0], color=S.FORWARD, lw=1.3, ls=(0, (3.4, 1.8)),
               label=r"forward Kalman $\pm 1\sigma$"),
        Line2D([0], [0], color=S.SMOOTH, lw=1.5,
               label=r"RTS, S2 state $\pm 1\sigma$"),
        Line2D([0], [0], color=S.GREEN, lw=1.3, ls=(0, (1.2, 1.3)),
               label="RTS, S6 state"),
    ]
    ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=6.4,
              handlelength=1.9, labelspacing=0.22, borderaxespad=0.2,
              handletextpad=0.5)


def panel_d(ax_line, ax_map, case, segments) -> None:
    sigma_f = case["s6_sigma_fwd"].mean(axis=1) * case_data.Z_RANGE_NM
    sigma_s = case["s6_sigma_smooth"].mean(axis=1) * case_data.Z_RANGE_NM
    lines = np.arange(sigma_f.size)

    for start, stop in segments:
        colour = S.GAP_FILL if stop - start > 1 else S.FLAG_FILL
        ax_line.axvspan(start - 0.5, stop + 0.5, color=colour, zorder=0)

    ax_line.plot(lines, sigma_f, color=S.FORWARD, linewidth=1.3,
                 ls=(0, (3.4, 1.8)), zorder=3)
    ax_line.plot(lines, sigma_s, color=S.SMOOTH, linewidth=1.4, zorder=4)
    S.style_axis(ax_line)
    ax_line.set_yscale("log")
    ax_line.set_xlim(0, lines[-1])
    ax_line.set_ylim(0.02, 400)
    ax_line.set_ylabel("posterior s.d. (nm)", labelpad=1.5)
    ax_line.tick_params(labelbottom=False)
    ax_line.legend(
        handles=[
            Line2D([0], [0], color=S.FORWARD, lw=1.3, ls=(0, (3.4, 1.8)),
                   label=r"forward $\sigma$ (Kalman)"),
            Line2D([0], [0], color=S.SMOOTH, lw=1.4,
                   label=r"smoothed $\sigma$ (RTS)"),
        ],
        loc="upper left", frameon=False, fontsize=6.4, handlelength=2.0,
        labelspacing=0.22, borderaxespad=0.2, handletextpad=0.5)
    ax_line.text(0.985, 0.60, "measurement information\nlost, then recovered",
                 transform=ax_line.transAxes, ha="right", va="bottom",
                 fontsize=6.5, color=S.GAP_EDGE, linespacing=1.25)
    ax_line.annotate(r"prior $P_{0}$", xy=(0, sigma_f[0]), xytext=(26, 45),
                     fontsize=6.3, color=S.MUTED, ha="left", va="center",
                     arrowprops=dict(arrowstyle="-", color=S.MUTED,
                                     linewidth=0.7, shrinkA=1, shrinkB=2))

    field = case["s6_sigma_smooth"].T * case_data.Z_RANGE_NM
    image = ax_map.imshow(field, aspect="auto", origin="lower", cmap="magma",
                          extent=(0, lines[-1], 0, field.shape[0]),
                          norm=LogNorm(vmin=0.02, vmax=1.0))
    ax_map.set_yticks([])
    ax_map.set_xlabel("slow-scan line  $k$")
    ax_map.tick_params(direction="out", width=0.9, length=3.2, colors=S.TEXT,
                       labelcolor=S.TEXT)
    for spine in ax_map.spines.values():
        spine.set_color(S.RULE)
        spine.set_linewidth(0.8)

    bar = ax_map.inset_axes([1.020, 0.0, 0.030, 1.0])
    colourbar = ax_map.figure.colorbar(image, cax=bar)
    colourbar.set_label("s.d. (nm)", fontsize=6.4, color=S.TEXT, labelpad=1.5)
    colourbar.ax.tick_params(labelsize=6.0, width=0.7, length=2.2,
                             colors=S.TEXT, labelcolor=S.TEXT)
    colourbar.ax.minorticks_off()
    colourbar.outline.set_linewidth(0.6)
    colourbar.outline.set_edgecolor(S.RULE)


# ── Assembly ──────────────────────────────────────────────────────────────────
def make_figure() -> plt.Figure:
    case = case_data.build_case()
    segments = case_data.gap_segments(case["mask"].any(axis=1))
    wide = max(segments, key=lambda seg: seg[1] - seg[0])
    column = _representative_column(case, wide)

    fig = plt.figure(figsize=(7.09, 5.25), facecolor="white")
    grid = fig.add_gridspec(
        2, 2, width_ratios=[1.26, 1.0], height_ratios=[1.0, 1.06],
        left=0.075, right=0.905, top=0.895, bottom=0.080,
        wspace=0.34, hspace=0.46,
    )

    panel_a(fig.add_subplot(grid[0, 0]))
    panel_b(fig.add_subplot(grid[0, 1]))
    panel_c(fig.add_subplot(grid[1, 0]), case, wide, column)

    lower_right = grid[1, 1].subgridspec(2, 1, height_ratios=[1.0, 0.36],
                                         hspace=0.16)
    panel_d(fig.add_subplot(lower_right[0]), fig.add_subplot(lower_right[1]),
            case, segments)

    S.panel_label(fig, 0.010, 0.955, "a", "State-space model of the scan")
    S.panel_label(fig, 0.565, 0.955, "b", "Quality-weighted update")
    S.panel_label(fig, 0.010, 0.470, "c", "Crash-gap reconstruction")
    S.panel_label(fig, 0.565, 0.470, "d", "Uncertainty through the gap")
    return fig


if __name__ == "__main__":
    figure = make_figure()
    png, pdf = S.save(figure, OUT / "figure_02")
    print("wrote", png)
    print("wrote", pdf)
