"""Run the classical baselines over the notebook-07 synthetic crash benchmark.

Produces ``results/baselines/baseline_comparison.csv`` (one row per case x method x mode)
and ``results/baselines/baseline_hyperparameters.json``.

Design notes
------------
* **Same images.**  Cases come from :mod:`case_bench`, which regenerates the
  published benchmark bit-exactly (verified against ``truth_sha256``).
* **Same metric definitions.**  RMSE, SSIM and PSD error are imported from
  ``spm_eval.metrics``, so baseline numbers are directly comparable with the
  Kalman numbers already in ``results/synthetic/crash_metrics.csv``.
* **Tuning is off-benchmark.**  Every hyperparameter is chosen on ten
  separately seeded tuning images and then frozen.  No benchmark case
  influences any baseline's settings.
* **Two modes, mirroring the Kalman study.**  ``automatic`` gives the baseline
  the naive trace/retrace average and no mask.  ``oracle_mask`` gives it the
  quality-fused image and the exact both-passes-failed mask, matching the
  fusion used by ``oracle_reconstruct`` in notebook 07.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

import _compat  # noqa: F401
import case_bench as cb
from baselines import BASELINES, LABELS, REFS
from spm_eval.metrics import psd_rmse, rmse, ssim

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "results" / "baselines"
OUT.mkdir(parents=True, exist_ok=True)

TUNE_SEED_BASE = cb.BASE_SEED + 900_000

# One hyperparameter per method, swept on the tuning split only.
SWEEPS = {
    "tv":  ("weight",   [0.002, 0.005, 0.01, 0.02, 0.04, 0.08, 0.15, 0.30]),
    "nlm": ("h_factor", [0.2, 0.35, 0.5, 0.8, 1.15, 1.6, 2.2, 3.0]),
    "cs":  ("lam",      [0.0005, 0.001, 0.002, 0.004, 0.008, 0.016, 0.032, 0.064]),
}

# The GP is deliberately absent from the sweep.  A stationary RBF prior cannot
# serve a smooth surface and a fractal one with the same length scales, so a
# single frozen pair would handicap it; instead ``gp_reconstruct`` reads both
# length scales off each image's own autocorrelation.  It therefore has no
# tuned hyperparameter at all.

# Tuning objective, copied from the benchmark's own success rule (notebook 07):
# minimise RMSE inside the failed region subject to adding no more than
# CLEAN_DAMAGE_BUDGET normalised-height RMSE outside it.  Optimising plain
# global RMSE instead drives every baseline to "do almost nothing", because
# clean pixels outnumber failed ones by two orders of magnitude.
CLEAN_DAMAGE_BUDGET = 0.01


# ── inputs ────────────────────────────────────────────────────────────────────
def blind_input(data):
    return 0.5 * (np.asarray(data.forward, float) + np.asarray(data.backward, float))


def oracle_input(data, trace_mask, retrace_mask):
    q_t = 1.0 - np.asarray(trace_mask, float)
    q_r = 1.0 - np.asarray(retrace_mask, float)
    denom = q_t + q_r
    w = np.divide(q_t, denom, out=np.full_like(q_t, 0.5), where=denom > 0)
    fused = w * np.asarray(data.forward, float) + (1.0 - w) * np.asarray(data.backward, float)
    both_failed = (np.asarray(trace_mask) > 0) & (np.asarray(retrace_mask) > 0)
    return fused, both_failed


# ── metrics ───────────────────────────────────────────────────────────────────
def region_rmse(pred, truth, region):
    region = np.asarray(region, bool)
    if not region.any():
        return np.nan
    return float(np.sqrt(np.mean((pred[region] - truth[region]) ** 2)))


def sq_roughness(a):
    a = np.asarray(a, float)
    return float(np.sqrt(np.mean((a - a.mean()) ** 2)))


def step_metrics(pred, truth):
    """Mean step height and 10-90 % edge width along the fast axis.

    Only meaningful for the terraced family; returned as NaN elsewhere by the
    caller.  Steps are located on the true surface so both are measured at the
    same places.
    """
    d_true = np.diff(truth, axis=1)
    thresh = np.percentile(np.abs(d_true), 99.0)
    edges = np.abs(d_true) >= max(thresh, 1e-6)
    if not edges.any():
        return np.nan, np.nan
    h_true = float(np.abs(d_true[edges]).mean())
    d_pred = np.diff(np.asarray(pred, float), axis=1)
    h_pred = float(np.abs(d_pred[edges]).mean())

    # Edge width: how far the predicted transition is smeared relative to truth.
    width_true = float(np.abs(d_true).sum() / max(np.abs(d_true).max(), 1e-9))
    width_pred = float(np.abs(d_pred).sum() / max(np.abs(d_pred).max(), 1e-9))
    return h_pred - h_true, width_pred / max(width_true, 1e-9)


def score_row(pred, data, corrupt, surface_type):
    truth = np.asarray(data.true_surface, float)
    pred = np.asarray(pred, float)
    clean = ~corrupt
    dh, wratio = step_metrics(pred, truth) if surface_type == "terraces" else (np.nan, np.nan)
    return {
        "global_rmse": float(rmse(pred, truth)),
        "global_ssim": float(ssim(pred, truth)),
        "psd_error": float(psd_rmse(pred, truth)),
        "rmse_corrupted": region_rmse(pred, truth, corrupt),
        "rmse_clean": region_rmse(pred, truth, clean),
        "sq_bias": sq_roughness(pred) - sq_roughness(truth),
        "sq_bias_rel": (sq_roughness(pred) - sq_roughness(truth)) / max(sq_roughness(truth), 1e-9),
        "step_height_bias": dh,
        "step_width_ratio": wratio,
    }


# ── tuning ────────────────────────────────────────────────────────────────────
def tuning_cases():
    """Ten images on fresh seeds: never part of the reported benchmark."""
    specs = [c for c in cb.CASES if c["name"] in
             {"clean", "gap_4", "gap_16", "partial_line", "trace_only"}]
    out = []
    for si, surface in enumerate(("smooth_red3_like", "rough")):
        for ci, spec in enumerate(specs):
            seed = TUNE_SEED_BASE + 1000 * si + ci
            data, tm, rm, _ = cb.make_case(surface, spec, seed)
            out.append((data, tm, rm))
    return out


def tune(verbose=True):
    cases = tuning_cases()
    chosen = {}
    for key, (param, values) in SWEEPS.items():
        fn = BASELINES[key]
        settings = [{param: v} for v in values]

        gap_scores, clean_damage = [], []
        for kwargs in settings:
            gaps, damage = [], []
            for data, tm, rm in cases:
                truth = np.asarray(data.true_surface, float)
                corrupt = (np.asarray(tm) > 0) | (np.asarray(rm) > 0)
                fused, both = oracle_input(data, tm, rm)
                pred = fn(fused, both if both.any() else None, **kwargs)
                clean = ~corrupt
                damage.append(region_rmse(pred, truth, clean)
                              - region_rmse(fused, truth, clean))
                if corrupt.any():
                    gaps.append(region_rmse(pred, truth, corrupt))
            gap_scores.append(float(np.mean(gaps)))
            clean_damage.append(float(np.mean(damage)))

        feasible = [i for i, d in enumerate(clean_damage) if d <= CLEAN_DAMAGE_BUDGET]
        pool = feasible or list(range(len(settings)))
        best = min(pool, key=lambda i: gap_scores[i])
        chosen[key] = settings[best]

        if verbose:
            marks = "".join("*" if i in feasible else "." for i in range(len(settings)))
            print(f"  {key:>4} -> {settings[best]}  gap RMSE {gap_scores[best]:.4f}"
                  f"  clean damage {clean_damage[best]:+.4f}")
            print(f"       feasible[{marks}]")
    return chosen


# ── main ──────────────────────────────────────────────────────────────────────
PARAMS_PATH = OUT / "baseline_hyperparameters.json"
PARTIAL = OUT / "_baseline_rows.jsonl"


def ensure_params():
    """Tune once and cache; later invocations reuse the frozen settings."""
    if PARAMS_PATH.exists() and PARAMS_PATH.stat().st_size:
        return json.loads(PARAMS_PATH.read_text())["chosen"]
    print("tuning baselines on 10 off-benchmark images ...")
    params = tune()
    PARAMS_PATH.write_text(json.dumps(
        {"tuning_seed_base": TUNE_SEED_BASE,
         "tuning_images": 10,
         "note": "tuned on separately seeded images; no benchmark case used",
         "chosen": params,
         "objective": ("minimise RMSE inside the failed region subject to clean-region "
                       f"RMSE damage <= {CLEAN_DAMAGE_BUDGET}"),
         "swept": {k: {"parameter": p, "values": v} for k, (p, v) in SWEEPS.items()},
         "gp": "length scales estimated per image from its own autocorrelation; "
               "no tuned hyperparameter"},
        indent=2))
    return params


def done_cases():
    if not PARTIAL.exists():
        return set()
    return {json.loads(line)["case_id"] for line in
            PARTIAL.read_text().splitlines() if line.strip()}


def main(budget_s=float(os.getenv("SPM_BUDGET_S", "1e9")), verify=True):
    """Resumable: run until the time budget, then exit; re-invoke to continue."""
    if verify and not PARTIAL.exists():
        print("verifying regenerated benchmark against the published manifest ...")
        n, bad = cb.verify_against_manifest()
        if bad:
            raise SystemExit(f"{len(bad)} of {n} cases do not reproduce: {bad[:3]}")
        print(f"  all {n} cases reproduce bit-exactly\n")

    params = ensure_params()
    already = done_cases()
    started = time.time()
    handle = PARTIAL.open("a")

    for case_id, surface, spec, seed, data, tm, rm in cb.iter_cases():
        if case_id in already:
            continue
        if time.time() - started > budget_s:
            print(f"budget reached; {len(already)} of 60 cases complete")
            handle.close()
            return False
        rows = []
        truth = np.asarray(data.true_surface, float)
        union = (np.asarray(tm) > 0) | (np.asarray(rm) > 0)
        blind = blind_input(data)
        fused, both = oracle_input(data, tm, rm)

        base = {"case_id": case_id, "surface_type": surface, "case": spec["name"],
                "seed": seed, "gap_width_lines": spec["width"],
                "passes_corrupted": spec["passes"]}

        for mode, image in (("automatic", blind), ("oracle_mask", fused)):
            rows.append({**base, "method": "input", "family": "raw",
                         "reference": "", "mode": mode, "runtime_s": 0.0,
                         **score_row(image, data, union, surface)})

        for key, fn in BASELINES.items():
            kw = params.get(key, {})
            for mode, image, mask in (("automatic", blind, None),
                                      ("oracle_mask", fused, both if both.any() else None)):
                t0 = time.time()
                pred = fn(image, mask, **kw)
                rows.append({**base, "method": key, "family": LABELS[key],
                             "reference": REFS[key], "mode": mode,
                             "runtime_s": time.time() - t0,
                             **score_row(pred, data, union, surface)})

        for row in rows:
            handle.write(json.dumps(row) + "\n")
        handle.flush()
        already.add(case_id)
        print(f"  {case_id}")

    handle.close()
    frame = pd.DataFrame([json.loads(line) for line in
                          PARTIAL.read_text().splitlines() if line.strip()])
    path = OUT / "baseline_comparison.csv"
    frame.sort_values(["surface_type", "case", "method", "mode"]).to_csv(path, index=False)
    print(f"\nwrote {path.relative_to(HERE.parent)}  ({len(frame)} rows)")
    return True


if __name__ == "__main__":
    finished = main()
    sys.exit(0 if finished else 3)
