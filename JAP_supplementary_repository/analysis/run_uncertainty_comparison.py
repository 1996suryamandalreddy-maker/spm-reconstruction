"""Coverage of the Kalman posterior and of the GP baseline, on the same cases.

Figure 5's calibration panel compares nominal interval coverage with empirical
coverage.  The published calibration study
(``results/uncertainty_calibration/``) covers the Kalman posterior only, and on
its own case set.  The Gaussian process is the one classical baseline that also
returns a posterior, so this script measures both on the *same* 60 crash
benchmark images, at four nominal levels, split by region.

Writes ``results/baselines/uncertainty_comparison.csv``.  Resumable: re-invoke until it
reports 60 of 60.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

import _compat  # noqa: F401
import case_bench as cb
from baselines.gpr import gp_reconstruct
from spm_reconstruct import get_model

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "results" / "baselines"
OUT.mkdir(parents=True, exist_ok=True)
PARTIAL = OUT / "_uncertainty_rows.jsonl"

MODEL_ID = "(S2, CT, GC, P2)"          # the model the crash benchmark reports
LEVELS = (0.5, 0.8, 0.9, 0.95)


def z_for(level):
    return math.sqrt(2.0) * _erfinv(level)


def _erfinv(y):
    # Newton refinement of Winitzki's approximation; scalar use only.
    a = 0.147
    ln = math.log(1.0 - y * y)
    t = 2.0 / (math.pi * a) + ln / 2.0
    x = math.copysign(math.sqrt(max(math.sqrt(t * t - ln / a) - t, 0.0)), y)
    for _ in range(4):
        x -= (math.erf(x) - y) / (2.0 / math.sqrt(math.pi) * math.exp(-x * x))
    return x


def coverage_rows(tag, pred, sigma, truth, corrupt, case_id, surface, case):
    err = np.abs(np.asarray(pred, float) - np.asarray(truth, float))
    sigma = np.maximum(np.asarray(sigma, float), 1e-9)
    regions = {"all": np.ones_like(err, bool), "clean": ~corrupt}
    if corrupt.any():
        regions["corrupt"] = corrupt
    rows = []
    for level in LEVELS:
        z = z_for(level)
        for region, sel in regions.items():
            rows.append({"case_id": case_id, "surface_type": surface, "case": case,
                         "estimator": tag, "region": region, "nominal": level,
                         "observed": float(np.mean(err[sel] <= z * sigma[sel])),
                         "mean_sigma": float(sigma[sel].mean()),
                         "rmse": float(np.sqrt(np.mean(err[sel] ** 2)))})
    return rows


def done_cases():
    if not PARTIAL.exists() or not PARTIAL.stat().st_size:
        return set()
    return {json.loads(line)["case_id"] for line in
            PARTIAL.read_text().splitlines() if line.strip()}


def main(budget_s=float(os.getenv("SPM_BUDGET_S", "1e9"))):
    model = get_model(MODEL_ID)
    already = done_cases()
    started = time.time()
    handle = PARTIAL.open("a")

    for case_id, surface, spec, seed, data, tm, rm in cb.iter_cases():
        if case_id in already:
            continue
        if time.time() - started > budget_s:
            handle.close()
            print(f"budget reached; {len(already)} of 60 complete")
            return False

        truth = np.asarray(data.true_surface, float)
        corrupt = (np.asarray(tm) > 0) | (np.asarray(rm) > 0)

        result = model.reconstruct(data)
        rows = coverage_rows("kalman_raw", result.reconstructed, result.uncertainty,
                             truth, corrupt, case_id, surface, spec["name"])

        q_t, q_r = 1.0 - np.asarray(tm, float), 1.0 - np.asarray(rm, float)
        denom = q_t + q_r
        w = np.divide(q_t, denom, out=np.full_like(q_t, 0.5), where=denom > 0)
        fused = w * np.asarray(data.forward, float) + (1 - w) * np.asarray(data.backward, float)
        both = (np.asarray(tm) > 0) & (np.asarray(rm) > 0)
        gp_mean, gp_sd = gp_reconstruct(fused, both if both.any() else None,
                                        return_std=True)
        rows += coverage_rows("gp", gp_mean, gp_sd, truth, corrupt,
                              case_id, surface, spec["name"])

        for row in rows:
            handle.write(json.dumps(row) + "\n")
        handle.flush()
        already.add(case_id)
        print(f"  {case_id}")

    handle.close()
    frame = pd.DataFrame([json.loads(line) for line in
                          PARTIAL.read_text().splitlines() if line.strip()])
    path = OUT / "uncertainty_comparison.csv"
    frame.to_csv(path, index=False)
    print(f"wrote {path.name}  ({len(frame)} rows)")
    return True


if __name__ == "__main__":
    sys.exit(0 if main() else 3)
