"""Reviewer 2, comment 1: held-out uncertainty calibration repeated for M07.

Protocol identical to the archived M08 experiment (notebook F05, analysis
version 2.0.0) except for the model and the input: 108 cases at 72 x 96 px,
three surface families, base seeds 91000/92000/93000 (calibration) and
101000/102000/103000 (test), seed = base + 100 * surface_index, contiguous
gaps of 0/1/2/4/8/16 lines.  M07 receives only the trace (``observed(10_000)``
in F05), so the uncertainty is that of the single-pass primary model.

The interval multiplier k_p is the p-quantile of |error| / sigma over all
calibration pixels; no test pixel enters the fit.  Coverage is then measured
on the 54 test cases (all / damaged / intact pixels), and - as a transfer
check that the reviewer's question implies - on the independent 60-case crash
benchmark of Fig. 3, whose surfaces, image size and failure layouts differ
from the calibration set.

Outputs in ``results/review/``:
  m07_calibration_multipliers.csv, m07_calibration_coverage.csv,
  m07_calibration_cases.csv, m07_calibration_transfer.csv
"""

from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter
from scipy.special import ndtri
from scipy.stats import spearmanr

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]

import case_bench as cb  # noqa: E402
import review_common as rc  # noqa: E402
from spm_data.surfaces import rough, step_terrace  # noqa: E402

OUT = ROOT / "results" / "review"
OUT.mkdir(parents=True, exist_ok=True)
UNC = ROOT / "results" / "uncertainty_calibration"

CAL_NY, CAL_NX = 72, 96
CAL_SIGMA_MEAS = 0.020
CAL_SURFACES = ("smooth_red3_like", "terraces", "rough")
CAL_GAPS = (0, 1, 2, 4, 8, 16)
LEVELS = (0.50, 0.80, 0.90, 0.95)
SPLITS = json.loads((UNC / "split_manifest.json").read_text())
SPLITS = {"calibration": tuple(SPLITS["calibration_base_seeds"]), "test": tuple(SPLITS["test_base_seeds"])}


def cal_normalize(z):
    z = np.asarray(z, dtype=np.float64)
    lo, hi = np.percentile(z, [0.1, 99.9])
    return np.clip((z - lo) / max(hi - lo, 1e-12), 0, 1).astype(np.float32)


def cal_surface(name, seed):  # verbatim from notebook F05
    rng = np.random.default_rng(seed)
    if name == "smooth_red3_like":
        yy, xx = np.mgrid[0:CAL_NY, 0:CAL_NX]
        field = gaussian_filter(rng.normal(size=(CAL_NY, CAL_NX)), sigma=(12, 18))
        broad = (0.32 * np.sin(2 * np.pi * xx / (1.35 * CAL_NX) + 0.4)
                 + 0.22 * np.cos(2 * np.pi * yy / (0.95 * CAL_NY) - 0.8))
        return cal_normalize(1.8 * field + broad)
    if name == "terraces":
        return step_terrace(CAL_NY, CAL_NX, rng, n_steps=7).astype(np.float32)
    if name == "rough":
        return rough(CAL_NY, CAL_NX, rng, beta=2.2).astype(np.float32)
    raise KeyError(name)


def cal_trace(name, seed, gap):  # the F05 trace pass, offset 10_000
    tr = cal_surface(name, seed)
    mask = np.zeros((CAL_NY, CAL_NX), dtype=bool)
    if gap:
        y0 = CAL_NY // 2 - gap // 2
        mask[y0:y0 + gap] = True
    rng = np.random.default_rng(seed + 10_000)
    scan = tr + rng.normal(0, CAL_SIGMA_MEAS, tr.shape)
    if gap:
        scan[mask] = rng.uniform(-0.30, 1.35, int(mask.sum()))
    return tr, scan.astype(np.float32), mask


VARIANTS = {"m07": rc.run_m07, "m07_sr": rc.run_m07_adaptive}
VARIANT = "m07"


def run_cal(item):
    split, si, name, base_seed, gap, variant = item
    seed = base_seed + 100 * si
    tr, obs, mask = cal_trace(name, seed, gap)
    r = VARIANTS[variant](rc.single_pass(obs, tr, mask))
    err = np.asarray(r.reconstructed, float) - tr
    sig = np.maximum(np.asarray(r.uncertainty, float), 1e-8)
    return dict(split=split, surface=name, seed=seed, gap_width=gap, error=err, sigma=sig, damaged=mask)


def run_bench(item):
    case_id, surface, spec, seed, variant = item
    data, tm, rm, _ = cb.make_case(surface, spec, seed)
    truth = np.asarray(data.true_surface, float)
    damaged = np.asarray(tm) > 0
    r = VARIANTS[variant](rc.single_pass(data.forward, truth, damaged))
    return dict(case_id=case_id, case=spec["name"], surface=surface, gap=spec["width"],
                error=np.asarray(r.reconstructed, float) - truth,
                sigma=np.maximum(np.asarray(r.uncertainty, float), 1e-8), damaged=damaged)


def coverage_table(records, k_of, label):
    rows = []
    for region in ("all", "damaged", "intact"):
        for p in LEVELS:
            vals = []
            for rec in records:
                use = (np.ones_like(rec["damaged"]) if region == "all"
                       else rec["damaged"] if region == "damaged" else ~rec["damaged"])
                if use.any():
                    vals.append(float(np.mean(np.abs(rec["error"][use]) <= k_of(p) * rec["sigma"][use])))
            rows.append(dict(set=label[0], method=label[1], region=region, nominal=p,
                             observed=float(np.mean(vals)), n_cases=len(vals)))
    return rows


def main():
    for variant in VARIANTS:
        run_variant(variant)


def run_variant(variant):
    started = time.time()
    tag = "m07" if variant == "m07" else "m07_sr"
    jobs = [(split, si, name, b, gap, variant) for split, bases in SPLITS.items()
            for si, name in enumerate(CAL_SURFACES) for b in bases for gap in CAL_GAPS]
    with ProcessPoolExecutor(2) as ex:
        records = list(ex.map(run_cal, jobs))
    print(f"[{variant}] {len(records)} calibration-protocol cases in {time.time() - started:.0f} s")

    cal = [r for r in records if r["split"] == "calibration"]
    test = [r for r in records if r["split"] == "test"]
    ratio = np.concatenate([np.abs(r["error"] / r["sigma"]).ravel() for r in cal])
    k = {p: float(np.quantile(ratio, p)) for p in LEVELS}
    pd.DataFrame([dict(nominal=p, gaussian_multiplier=float(ndtri((1 + p) / 2)),
                       calibrated_multiplier=k[p], n_calibration_pixels=int(ratio.size),
                       model=("M07 (S2, CT, G0, P1)" if variant == "m07" else "M07 with self-referenced settings (Sec. S16)")) for p in LEVELS]
                 ).to_csv(OUT / f"{tag}_calibration_multipliers.csv", index=False)

    rows = coverage_table(test, lambda p: float(ndtri((1 + p) / 2)), ("heldout_test", "raw_gaussian"))
    rows += coverage_table(test, lambda p: k[p], ("heldout_test", "calibrated"))

    err = np.concatenate([np.abs(r["error"]).ravel() for r in test])
    sig = np.concatenate([r["sigma"].ravel() for r in test])
    rho = float(spearmanr(err, sig).correlation)

    case_rows = [dict(split=r["split"], surface=r["surface"], seed=r["seed"], gap_width=r["gap_width"],
                      rmse=float(np.sqrt(np.mean(r["error"] ** 2))), mean_sigma=float(r["sigma"].mean()),
                      coverage95_raw=float(np.mean(np.abs(r["error"]) <= ndtri(0.975) * r["sigma"])),
                      coverage95_cal=float(np.mean(np.abs(r["error"]) <= k[0.95] * r["sigma"])))
                 for r in records]
    pd.DataFrame(case_rows).to_csv(OUT / f"{tag}_calibration_cases.csv", index=False)

    # Transfer: apply the calibration-set multipliers to the separate crash benchmark.
    bench_items = [(f"{s}__{c['name']}", s, c, cb.BASE_SEED + 1000 * si + ci, variant)
                   for si, s in enumerate(cb.SURFACES) for ci, c in enumerate(cb.CASES)]
    with ProcessPoolExecutor(2) as ex:
        bench = list(ex.map(run_bench, bench_items))
    rows += coverage_table(bench, lambda p: float(ndtri((1 + p) / 2)), ("crash_benchmark_transfer", "raw_gaussian"))
    rows += coverage_table(bench, lambda p: k[p], ("crash_benchmark_transfer", "calibrated"))
    cov = pd.DataFrame(rows)
    cov["spearman_err_sigma_test"] = rho
    cov.to_csv(OUT / f"{tag}_calibration_coverage.csv", index=False)

    # Transfer by gap width (calibrated 95 %), damaged pixels only.
    tr_rows = []
    for rec in bench:
        d = rec["damaged"]
        if not d.any():
            continue
        e, s = np.abs(rec["error"][d]), rec["sigma"][d]
        tr_rows.append(dict(case_id=rec["case_id"], case=rec["case"], gap=rec["gap"],
                            coverage95_raw=float(np.mean(e <= ndtri(0.975) * s)),
                            coverage95_cal=float(np.mean(e <= k[0.95] * s))))
    pd.DataFrame(tr_rows).to_csv(OUT / f"{tag}_calibration_transfer.csv", index=False)
    print(cov.pivot_table(index=["set", "method", "region"], columns="nominal", values="observed").round(3))
    print("k_p:", {p: round(v, 3) for p, v in k.items()}, " Spearman(|e|, sigma) test:", round(rho, 3))


if __name__ == "__main__":
    main()
