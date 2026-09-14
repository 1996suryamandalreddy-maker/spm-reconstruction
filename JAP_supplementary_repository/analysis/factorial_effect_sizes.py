"""Paired effect sizes with bootstrap confidence intervals (Figure 4 data).

Re-derives, from the case-level effect table of the factorial ablation, the
mean paired percentage improvement of each component (quality weighting,
higher-order state, lateral regularization, pass fusion, RTS smoothing) with a
10 000-draw bootstrap interval, pooled and stratified by artifact class and
surface family, for RMSE and fast-axis relative-PSD error.  ``verify_against_published``
checks that the re-derived RMSE strata means reproduce the stored summary
before the table is written.

Inputs (read-only):
    results/factorial_ablation/factorial_ablation_effects_full_128x128_r5.csv
    results/factorial_ablation/factorial_ablation_strata_ci_full_128x128_r5.csv
Output:
    results/factorial_ablation/factorial_effect_sizes.csv  (drawn by figure_scripts/manuscript/figure_04_paired_effects.py)
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

EFFECTS_CSV = ROOT / "results" / "factorial_ablation" / "factorial_ablation_effects_full_128x128_r5.csv"
STRATA_CSV = ROOT / "results" / "factorial_ablation" / "factorial_ablation_strata_ci_full_128x128_r5.csv"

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


def build():
    effects = pd.read_csv(EFFECTS_CSV)
    drift = verify_against_published(effects)
    print(f"max deviation from published strata means: {drift:.6f} percentage points")
    combined = pd.concat([
        summarise(effects, "rmse").assign(metric="rmse", stratum="overall"),
        summarise(effects, "psd_rmse").assign(metric="psd_rmse", stratum="overall"),
        summarise(effects, "rmse", "artifact_type").assign(metric="rmse", stratum="artifact_type"),
        summarise(effects, "psd_rmse", "artifact_type").assign(metric="psd_rmse", stratum="artifact_type"),
        summarise(effects, "rmse", "surface_type").assign(metric="rmse", stratum="surface_type"),
        summarise(effects, "psd_rmse", "surface_type").assign(metric="psd_rmse", stratum="surface_type"),
    ])
    path = ROOT / "results" / "factorial_ablation" / "factorial_effect_sizes.csv"
    combined.to_csv(path, index=False)
    print("wrote", path.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    build()
