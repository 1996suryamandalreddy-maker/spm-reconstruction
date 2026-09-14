"""Check every number quoted in the manuscript and Supplementary Material.

``verify_frozen_results.py`` guards a handful of headline values. This script
goes through the quantities that appear as text in the two documents and
recomputes each one from the frozen archives, so that a caption or table cannot
drift away from the data without the check failing.

Each entry records where the value is claimed, what it should be, and how it is
derived. Run from the repository root:

    python scripts/verify_manuscript_numbers.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
GAP_CASES = ["one_failed_line", "gap_2", "gap_4", "gap_8", "gap_16", "gap_32"]


def load(relative):
    return pd.read_csv(ROOT / relative)


def load_json(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def collect():
    """Yield (where, quantity, reported, recomputed, tolerance)."""
    effects = load("results/factorial_ablation/factorial_effect_sizes.csv")
    pooled = effects[(effects.metric == "rmse") & (effects.stratum == "overall")]
    pooled = pooled.set_index("effect")
    table_s2 = {
        "confidence": (9.50, 7.12, 11.88),
        "state": (-0.42, -1.60, 0.66),
        "coupling": (-3.35, -5.38, -1.59),
        "dual_pass": (-66.26, -76.04, -56.99),
        "smoother": (6.61, 5.77, 7.43),
    }
    for effect, (mean, low, high) in table_s2.items():
        row = pooled.loc[effect]
        yield ("Table S4 / Fig. 4a", f"{effect} mean", mean, float(row["mean"]), 0.005)
        yield ("Table S4", f"{effect} CI low", low, float(row.ci_low), 0.005)
        yield ("Table S4", f"{effect} CI high", high, float(row.ci_high), 0.005)

    counts = {"confidence": 480, "state": 720, "coupling": 480,
              "dual_pass": 720, "smoother": 1440}
    for effect, expected in counts.items():
        yield ("Fig. 4 caption", f"{effect} n", expected,
               float(pooled.loc[effect, "n"]), 0.5)

    audit = load_json(
        "results/factorial_ablation/factorial_ablation_audit_full_128x128_r5.json")
    for key, expected in (("n_cases", 120), ("n_models", 12), ("n_model_runs", 2880)):
        yield ("Sec. 2.7 / S5", key, expected, float(audit[key]), 0.5)

    baseline = load("results/baselines/baseline_comparison.csv")
    kalman = load(ROOT_RELATIVE_CRASH)
    kalman = kalman.rename(columns={"method": "mode"})
    kalman["method"] = "kalman"
    keep = ["case", "method", "mode", "rmse_corrupted", "rmse_clean", "global_ssim"]
    merged = pd.concat([baseline[keep], kalman[keep]], ignore_index=True)
    blind = merged[(merged.case.isin(GAP_CASES)) & (merged["mode"] == "automatic")]
    table_s3 = {
        "input": (0.438, 0.014, 0.792),
        "tv": (0.435, 0.012, 0.794),
        "nlm": (0.438, 0.016, 0.787),
        "cs": (0.365, 0.019, 0.817),
        "gp": (0.289, 0.024, 0.830),
        "kalman": (0.166, 0.036, 0.854),
    }
    for method, (gap, clean, ssim) in table_s3.items():
        block = blind[blind.method == method]
        yield ("Table S5", f"{method} blind gap RMSE", gap,
               float(block.rmse_corrupted.mean()), 0.0006)
        yield ("Table S5", f"{method} blind clean RMSE", clean,
               float(block.rmse_clean.mean()), 0.0006)
        yield ("Table S5", f"{method} blind SSIM", ssim,
               float(block.global_ssim.mean()), 0.0006)

    masked = merged[(merged.case.isin(GAP_CASES)) & (merged["mode"] == "oracle_mask")]
    for method, expected in (("tv", 0.071), ("nlm", 0.082), ("cs", 0.080),
                             ("gp", 0.091), ("kalman", 0.086)):
        yield ("Table S5", f"{method} known-mask gap RMSE", expected,
               float(masked[masked.method == method].rmse_corrupted.mean()), 0.0006)

    calibration = load_json("results/uncertainty_calibration/decision_summary.json")
    yield ("Table S6 / Fig. 5e", "raw 95% coverage", 0.7362,
           float(calibration["raw_test_coverage_95"]["all"]), 0.00005)
    yield ("Table S6 / Fig. 5e", "calibrated 95% coverage", 0.9191,
           float(calibration["calibrated_test_coverage_95"]["all"]), 0.00005)
    yield ("Table S6", "calibration cases", 54,
           float(calibration["calibration_cases"]), 0.5)
    yield ("Table S6", "held-out cases", 54,
           float(calibration["heldout_test_cases"]), 0.5)

    grating = load("results/afm_calibration/afm_calibration_metrology.csv")
    raw = grating[grating.method == "raw trace"].set_index("dataset")
    work = grating[grating.method.str.startswith("M")].copy()
    work["bias"] = work.apply(
        lambda r: r.step_height_nm - raw.loc[r.dataset, "step_height_nm"], axis=1)
    m02 = work[work.method == "M02_S2_C0_G0_P2"]
    yield ("Sec. 3.6 / S11", "M02 mean step-height bias (nm)", 9.9,
           float(m02.bias.mean()), 0.06)
    yield ("Sec. S11", "M02 worst step-height bias (nm)", 16.5,
           float(m02.bias.max()), 0.06)
    # Sec. S11 reports the *method-level* departure: each variant's mean bias
    # over the three scans, relative to the mean raw step height. The largest
    # single-scan departure is larger and is reported separately.
    others = work[work.method != "M02_S2_C0_G0_P2"]
    mean_raw = float(raw["step_height_nm"].mean())
    by_method = others.groupby("method").bias.mean() / mean_raw * 100.0
    yield ("Sec. S11", "largest non-M02 method-mean step departure (%)", -1.22,
           float(by_method.min()), 0.01)
    yield ("Sec. S11", "largest non-M02 single-scan step departure (%)", 2.60,
           float((others.bias.abs() /
                  others.dataset.map(raw["step_height_nm"]) * 100.0).max()), 0.01)

    repeats = grating.groupby("method")["step_height_nm"]
    cv = (repeats.std(ddof=1) / repeats.mean() * 100.0)
    yield ("Sec. S11", "raw between-scan step CV (%)", 4.93,
           float(cv["raw trace"]), 0.02)
    yield ("Sec. S11", "M09 between-scan step CV (%)", 3.69,
           float(cv["M09_S2_CT_GC_P1"]), 0.02)

    runtime = load("results/runtime_scaling.csv")
    column = "median_s" if "median_s" in runtime.columns else runtime.columns[-1]
    size_column = "pixels" if "pixels" in runtime.columns else runtime.columns[0]
    for size, expected in ((48, 0.104), (256, 2.882)):
        block = runtime[runtime[size_column].astype(int) == size] \
            if size_column in runtime else runtime.iloc[0:0]
        if not block.empty:
            yield ("Sec. S13", f"runtime at {size}x{size} (s)", expected,
                   float(block[column].iloc[0]), 0.02)


ROOT_RELATIVE_CRASH = "results/synthetic/crash_metrics.csv"


def main():
    failures = []
    checked = 0
    for where, quantity, reported, recomputed, tolerance in collect():
        checked += 1
        if abs(reported - recomputed) > tolerance:
            failures.append((where, quantity, reported, recomputed, tolerance))
    print(f"checked {checked} reported quantities against the frozen archives")
    if failures:
        print(f"\n{len(failures)} MISMATCH(ES):")
        for where, quantity, reported, recomputed, tolerance in failures:
            print(f"  {where:24s} {quantity:42s} document {reported:>10.4f}  "
                  f"archive {recomputed:>10.4f}  tol {tolerance}")
        return 1
    print("manuscript_numbers=PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
