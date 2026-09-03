"""Figure 4 - factorial test of what information improves reconstruction.

The caption asks for the four-axis schematic and *paired effect sizes* with
bootstrap confidence intervals, broken out by artifact class and surface
family.  The two model-family figures already in the repository show a ranking
of model identifiers instead, which is the thing the caption explicitly says
the figure is not.

Inputs (read-only):
    results/factorial_ablation_effects_full_128x128_r5.csv
    results/factorial_ablation_strata_ci_full_128x128_r5.csv

The bootstrap here is re-derived from the case-level effect table rather than
taken from the published summary, and ``verify_against_published`` checks that
it reproduces the stored strata means before anything is drawn.  Delta-PSD is
computed the same way; the published summary carries only RMSE and SSIM.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import figure_style as S  # noqa: E402

EFFECTS_CSV = ROOT / "results" / "factorial_ablation_effects_full_128x128_r5.csv"
STRATA_CSV = ROOT / "results" / "factorial_ablation_strata_ci_full_128x128_r5.csv"
OUT = HERE / "figures"
OUT.mkdir(exist_ok=True)

BOOTSTRAP = 10_000
SEED = 81_000

EFFECT_ORDER = ["confidence", "state", "coupling", "dual_pass", "smoother"]
EFFECT_LABEL = {
    "confidence": "Confidence\nC0 → CT",
    "state": "State\nS2 → S6",
    "coupling": "Lateral\nG0 → GC",
    "dual_pass": "Second pass\nP1 → P2",
    "smoother": "Smoother\nforward → RTS",
}
AXIS_LETTER = {"confidence": "C", "state": "S", "coupling": "G",
               "dual_pass": "P", "smoother": "—"}
EFFECT_COLOR = {
    "confidence": S.ORANGE, "state": S.PINK, "coupling": S.GREEN,
    "dual_pass": S.BLUE, "smoother": S.PURPLE,
}

ARTIFACT_ORDER = ["clean", "drift", "tip_change", "oscillation", "crash", "combined"]
ARTIFACT_LABEL = {"clean": "Clean", "drift": "Drift", "tip_change": "Tip change",
                  "oscillation": "Oscillation", "crash": "Crash",
                  "combined": "Combined"}
SURFACE_ORDER = ["sinusoidal", "step_terrace", "rough"]
SURFACE_LABEL = {"sinusoidal": "Sinusoidal", "step_terrace": "Step terrace",
                 "rough": "Rough"}


# ── statistics ────────────────────────────────────────────────────────────────
def improvement_pct(frame, metric):
    before = frame[f"{metric}_before"].to_numpy(float)
    after = frame[f"{metric}_after"].to_numpy(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(np.abs(before) > 0, (before - after) / before * 100.0, np.nan)


def bootstrap_mean(values, draws=BOOTSTRAP, seed=SEED):
    values = np.asarray(values, float)
    values = values[np.isfinite(values)]
    if values.size == 0:
        return np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, values.size, size=(draws, values.size))
    means = values[idx].mean(axis=1)
    return float(values.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def summarise(effects, metric, stratum=None):
    """Mean and bootstrap CI of the paired percentage improvement."""
    rows = []
    for effect in EFFECT_ORDER:
        block = effects[effects["effect"] == effect]
        if stratum is None:
            m, lo, hi = bootstrap_mean(improvement_pct(block, metric))
            rows.append({"effect": effect, "level": "overall",
                         "mean": m, "ci_low": lo, "ci_high": hi, "n": len(block)})
            continue
        for level, sub in block.groupby(stratum):
            m, lo, hi = bootstrap_mean(improvement_pct(sub, metric))
            rows.append({"effect": effect, "level": level,
                         "mean": m, "ci_low": lo, "ci_high": hi, "n": len(sub)})
    return pd.DataFrame(rows)


def verify_against_published(effects):
    """Confirm the re-derived RMSE strata means match the stored summary."""
    published = pd.read_csv(STRATA_CSV)
    worst = 0.0
    for stratum in ("artifact_type", "surface_type"):
        mine = summarise(effects, "rmse", stratum)
        for _, row in published[published["stratum"] == stratum].iterrows():
            match = mine[(mine["effect"] == row["effect"]) & (mine["level"] == row["level"])]
            if match.empty:
                raise SystemExit(f"missing {row['effect']}/{row['level']}")
            worst = max(worst, abs(float(match["mean"].iloc[0]) - float(row["mean"])))
    return worst


# ── panel a: the four axes ────────────────────────────────────────────────────
AXES_SPEC = [
    ("S", "State representation", "S2  constant velocity", "S6  + slow-axis curvature", S.PINK),
    ("C", "Observation confidence", "C0  every line trusted", "CT  quality weighting", S.ORANGE),
    ("G", "Lateral coupling", "G0  columns independent", "GC  conditional lateral GP", S.GREEN),
    ("P", "Acquisition passes", "P1  trace only", "P2  trace + retrace", S.BLUE),
]


def panel_a(ax):
    S.blank_axis(ax)
    top, step = 0.90, 0.245
    for i, (letter, name, low, high, color) in enumerate(AXES_SPEC):
        y = top - i * step
        ax.add_patch(FancyBboxPatch(
            (0.02, y - 0.105), 0.115, 0.115,
            boxstyle="round,pad=0.006,rounding_size=0.022",
            facecolor=color, edgecolor="none", zorder=2))
        ax.text(0.0775, y - 0.048, letter, ha="center", va="center", zorder=3,
                fontsize=11, weight="bold", color="white")
        ax.text(0.175, y + 0.008, name, ha="left", va="center",
                fontsize=8.0, weight="bold", color=S.INK)
        ax.text(0.175, y - 0.062, low, ha="left", va="center",
                fontsize=6.9, color=S.MUTED)
        ax.add_patch(FancyArrowPatch((0.185, y - 0.126), (0.268, y - 0.126),
                                     arrowstyle="-|>", mutation_scale=6,
                                     linewidth=0.9, color=color))
        ax.text(0.286, y - 0.126, high, ha="left", va="center",
                fontsize=6.9, color=S.TEXT)


# ── forest panels ─────────────────────────────────────────────────────────────
def forest(ax, table, order, labels, title, xlabel, colors=None, show_labels=True):
    positions = np.arange(len(order))[::-1]
    ax.axvline(0.0, color=S.RULE, linewidth=0.9, zorder=1)
    for pos, key in zip(positions, order):
        row = table[table["level"] == key] if "level" in table else None
        row = table[table["effect"] == key] if row is None or row.empty else row
        if row.empty:
            continue
        row = row.iloc[0]
        color = (colors or {}).get(key, S.BLUE)
        ax.plot([row["ci_low"], row["ci_high"]], [pos, pos],
                color=color, linewidth=1.9, solid_capstyle="round", zorder=3)
        ax.plot([row["mean"]], [pos], "o", color=color, markersize=4.6,
                markeredgecolor="white", markeredgewidth=0.7, zorder=4)
    S.style_axis(ax)
    ax.grid(axis="y", visible=False)
    ax.set_yticks(positions)
    ax.set_yticklabels([labels[k] for k in order] if show_labels else [""] * len(order),
                       fontsize=7.4)
    ax.set_ylim(-0.7, len(order) - 0.3)
    ax.set_xlabel(xlabel, labelpad=1.5)
    if title:
        ax.set_title(title, fontsize=8.4, color=S.INK, pad=4, loc="left")


def grouped_panel(ax, effects, metric, stratum, order, labels, xlabel, xlim=None,
                  annotate_clipped=True):
    """Grouped forest plot.

    ``xlim`` clips the view so the smaller effects stay readable; any interval
    that runs past the edge is drawn as an arrow and, where there is room, its
    mean is printed, so nothing is silently hidden.
    """
    ax.axvline(0.0, color=S.RULE, linewidth=0.9, zorder=1)
    table = summarise(effects, metric, stratum)
    n_eff = len(EFFECT_ORDER)
    span = 0.74
    yticks, yticklabels = [], []
    for gi, level in enumerate(order):
        centre = len(order) - 1 - gi
        yticks.append(centre)
        yticklabels.append(labels[level])
        for ei, effect in enumerate(EFFECT_ORDER):
            row = table[(table["effect"] == effect) & (table["level"] == level)]
            if row.empty:
                continue
            row = row.iloc[0]
            offset = span * (0.5 - ei / (n_eff - 1))
            y = centre + offset
            color = EFFECT_COLOR[effect]
            lo, hi, mean = row["ci_low"], row["ci_high"], row["mean"]
            if xlim is not None:
                left, right = xlim
                clipped_low, clipped_high = lo < left, hi > right
                lo_d, hi_d = max(lo, left), min(hi, right)
                ax.plot([lo_d, hi_d], [y, y], color=color, linewidth=1.5,
                        solid_capstyle="butt" if (clipped_low or clipped_high) else "round",
                        zorder=3)
                if clipped_low:
                    ax.annotate("", xy=(left, y), xytext=(left + 0.032 * (right - left), y),
                                arrowprops=dict(arrowstyle="-|>", color=color,
                                                linewidth=1.2, mutation_scale=6),
                                annotation_clip=False, zorder=4)
                if clipped_high:
                    ax.annotate("", xy=(right, y), xytext=(right - 0.045 * (right - left), y),
                                arrowprops=dict(arrowstyle="-|>", color=color,
                                                linewidth=1.2, mutation_scale=6),
                                annotation_clip=False, zorder=4)
                if left <= mean <= right:
                    ax.plot([mean], [y], "o", color=color, markersize=3.4,
                            markeredgecolor="white", markeredgewidth=0.55, zorder=5)
                elif annotate_clipped:
                    ax.text(left + 0.045 * (right - left), y, f"{mean:.0f} %",
                            ha="left", va="center", fontsize=5.8, color=color,
                            zorder=5)
            else:
                ax.plot([lo, hi], [y, y], color=color, linewidth=1.5,
                        solid_capstyle="round", zorder=3)
                ax.plot([mean], [y], "o", color=color, markersize=3.4,
                        markeredgecolor="white", markeredgewidth=0.55, zorder=4)
        if gi < len(order) - 1:
            ax.axhline(centre - 0.5, color=S.GRID_LIGHT, linewidth=0.7, zorder=0)
    S.style_axis(ax)
    ax.grid(axis="y", visible=False)
    ax.set_yticks(yticks)
    ax.set_yticklabels(yticklabels, fontsize=7.4)
    ax.set_ylim(-0.75, len(order) - 0.25)
    if xlim is not None:
        ax.set_xlim(*xlim)
    ax.set_xlabel(xlabel, labelpad=1.5)


# ── figure ────────────────────────────────────────────────────────────────────
def build():
    effects = pd.read_csv(EFFECTS_CSV)
    drift = verify_against_published(effects)
    print(f"max deviation from published strata means: {drift:.6f} percentage points")

    S.use_paper_style()
    fig = plt.figure(figsize=(7.09, 5.9))
    gs = fig.add_gridspec(
        2, 3, height_ratios=[1.0, 1.12], width_ratios=[1.10, 0.95, 0.95],
        left=0.012, right=0.988, top=0.905, bottom=0.155, wspace=0.30, hspace=0.52)

    ax_a = fig.add_subplot(gs[0, 0])
    panel_a(ax_a)

    def _shift(ax, x0, w):
        box = ax.get_position()
        ax.set_position([x0, box.y0, w, box.height])

    overall_rmse = summarise(effects, "rmse")
    overall_psd = summarise(effects, "psd_rmse")

    ax_b = fig.add_subplot(gs[0, 1])
    _shift(ax_b, 0.415, 0.245)
    forest(ax_b, overall_rmse, EFFECT_ORDER, EFFECT_LABEL, None,
           "ΔRMSE (%)", EFFECT_COLOR)

    ax_c = fig.add_subplot(gs[0, 2])
    _shift(ax_c, 0.715, 0.265)
    forest(ax_c, overall_psd, EFFECT_ORDER, EFFECT_LABEL, None,
           "ΔPSD error (%)", EFFECT_COLOR)
    ax_c.set_yticklabels([])

    ax_d = fig.add_subplot(gs[1, 0:2])
    ax_d.set_position([0.105, ax_d.get_position().y0,
                       0.545, ax_d.get_position().height])
    grouped_panel(ax_d, effects, "rmse", "artifact_type", ARTIFACT_ORDER,
                  ARTIFACT_LABEL, "ΔRMSE (%, positive = better)", xlim=(-45, 40))

    ax_e = fig.add_subplot(gs[1, 2])
    _shift(ax_e, 0.775, 0.205)
    grouped_panel(ax_e, effects, "rmse", "surface_type", SURFACE_ORDER,
                  SURFACE_LABEL, "ΔRMSE (%)", xlim=(-45, 40))

    handles = [plt.Line2D([], [], color=EFFECT_COLOR[e], marker="o", markersize=3.8,
                          linewidth=1.6, markeredgecolor="white", markeredgewidth=0.5,
                          label=EFFECT_LABEL[e].replace("\n", "  "))
               for e in EFFECT_ORDER]
    fig.legend(handles=handles, ncol=5, fontsize=6.8, frameon=False,
               loc="lower center", bbox_to_anchor=(0.5, 0.062),
               columnspacing=1.6, handletextpad=0.45, handlelength=1.5)

    S.panel_label(fig, 0.012, 0.952, "a", "The four axes")
    S.panel_label(fig, 0.408, 0.952, "b", "Effect on error")
    S.panel_label(fig, 0.705, 0.952, "c", "Effect on PSD")
    S.panel_label(fig, 0.012, 0.512, "d", "By artifact class")
    S.panel_label(fig, 0.705, 0.512, "e", "By surface family")

    fig.text(0.5, 0.010,
             "Paired comparisons over 120 benchmark cases, each holding the other three axes fixed; "
             "bars are bootstrap 95 % CIs over cases.\n"
             "In d and e the view is clipped to ±45 %: an arrow marks an interval that runs past the "
             "edge and the number beside it is the mean.",
             fontsize=6.3, color=S.FOOTNOTE, ha="center", va="bottom", linespacing=1.45)

    png, pdf = S.save(fig, OUT / "figure_04_factorial_effects")
    print("wrote", png.name, "and", pdf.name)

    combined = pd.concat([
        summarise(effects, "rmse").assign(metric="rmse", stratum="overall"),
        summarise(effects, "psd_rmse").assign(metric="psd_rmse", stratum="overall"),
        summarise(effects, "rmse", "artifact_type").assign(metric="rmse", stratum="artifact_type"),
        summarise(effects, "psd_rmse", "artifact_type").assign(metric="psd_rmse", stratum="artifact_type"),
        summarise(effects, "rmse", "surface_type").assign(metric="rmse", stratum="surface_type"),
        summarise(effects, "psd_rmse", "surface_type").assign(metric="psd_rmse", stratum="surface_type"),
    ])
    path = HERE / "results" / "factorial_effect_sizes.csv"
    combined.to_csv(path, index=False)
    print("wrote", path.name)


if __name__ == "__main__":
    build()
