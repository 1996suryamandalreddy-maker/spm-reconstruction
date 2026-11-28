"""Reviewer 2, comments 1 and 2: matched M07 baselines and mask-controlled repairs.

Runs on the same 60 regenerated crash-benchmark cases as Fig. 3 / Fig. 5
(``case_bench``, verified bit-exactly against ``results/synthetic/case_manifest.csv``),
but with the primary single-pass model M07 and a single-pass input for every
method, so that no method sees the retrace.

For every case the reconstructed pass is the TRACE.  Its true damage mask is
``trace_mask``; the retrace is never used.

Methods (``method`` x ``mask_source``)
--------------------------------------
input            unprocessed trace
m07   / auto     published M07, unchanged
m07   / true     same S2 filter + RTS, quality = 1 - true mask (detector bypassed)
m07_sr/ auto     M07 with the self-referenced settings of Sec. S16 (review_common.run_m07_adaptive)
m07_sr/ true     S16 process-noise setting, quality = 1 - true mask
restore_m07(_sr) detect-and-replace: M07 estimate on flagged lines, measurement elsewhere
interp/ auto     linear slow-axis interpolation over lines with M07 quality < 0.5
interp/ true     linear slow-axis interpolation over the true failed pixels
tv, nlm, cs, gp / blind   baseline on the trace, no mask
tv, nlm, cs, gp / auto    baseline inpainting with the M07-detected line mask
tv, nlm, cs, gp / true    baseline inpainting with the true mask

Baseline hyperparameters are the frozen values in
``results/baselines/baseline_hyperparameters.json`` (tuned off-benchmark).

Output: ``results/review/m07_crash_benchmark.csv`` (one row per case x method x mask)
and ``results/review/m07_crash_detection.csv`` (line-detection statistics).
"""

from __future__ import annotations

import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import ndtri

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]

import case_bench as cb  # noqa: E402
import review_common as rc  # noqa: E402
from baselines import BASELINES  # noqa: E402

OUT = ROOT / "results" / "review"
OUT.mkdir(parents=True, exist_ok=True)
PARAMS = json.loads((ROOT / "results" / "baselines" / "baseline_hyperparameters.json").read_text())["chosen"]
PARAMS["gp"] = {}
Z95 = float(ndtri(0.975))


def one_case(item):
    case_id, surface, spec, seed = item
    data, tm, rm, _ = cb.make_case(surface, spec, seed)
    truth = np.asarray(data.true_surface, float)
    obs = np.asarray(data.forward, float)
    damaged = np.asarray(tm) > 0
    base = dict(case_id=case_id, surface_type=surface, case=spec["name"], seed=seed,
                gap_width_lines=spec["width"], passes_corrupted=spec["passes"],
                trace_damaged=bool(damaged.any()), n_damaged=int(damaged.sum()))
    scan = rc.single_pass(obs, truth, damaged)
    rows, det = [], []

    def add(method, mask_source, pred, runtime, sigma=None):
        row = {**base, "method": method, "mask_source": mask_source, "runtime_s": runtime,
               **rc.score(pred, truth, obs, damaged, cb.SIGMA_MEAS)}
        if sigma is not None:
            e = np.abs(np.asarray(pred, float) - truth)
            inside = e <= Z95 * np.asarray(sigma, float)
            row["coverage95_all"] = float(inside.mean())
            row["coverage95_damaged"] = float(inside[damaged].mean()) if damaged.any() else np.nan
            row["mean_sigma_damaged"] = float(np.asarray(sigma)[damaged].mean()) if damaged.any() else np.nan
            row["mean_sigma_intact"] = float(np.asarray(sigma)[~damaged].mean())
        rows.append(row)

    add("input", "none", obs, 0.0)

    t0 = time.time(); auto = rc.run_m07(scan); t_auto = time.time() - t0
    add("m07", "auto", auto.reconstructed, t_auto, auto.uncertainty)
    t0 = time.time(); known = rc.run_m07(scan, quality=1.0 - damaged.astype(np.float32))
    add("m07", "true", known.reconstructed, time.time() - t0, known.uncertainty)

    t0 = time.time(); sr = rc.run_m07_adaptive(scan); t_sr = time.time() - t0
    add("m07_sr", "auto", sr.reconstructed, t_sr, sr.uncertainty)
    sr_true = rc.run_m07(scan, quality=1.0 - damaged.astype(np.float32), params=sr.params)
    add("m07_sr", "true", sr_true.reconstructed, 0.0, sr_true.uncertainty)

    masks = {"auto": rc.detected_line_mask(auto.quality, rc.DEFAULT_LINE_THRESHOLD), "true": damaged}
    sr_mask = rc.detected_line_mask(sr.quality, rc.DEFAULT_LINE_THRESHOLD)
    add("interp", "auto_sr", rc.line_interpolate(obs, sr_mask), 0.0)
    add("restore_m07", "auto", rc.restore_intact(auto.reconstructed, obs, masks["auto"]), 0.0)
    add("restore_m07_sr", "auto_sr", rc.restore_intact(sr.reconstructed, obs, sr_mask), 0.0)
    det.append({**base, "threshold": 0.5, "detector": "self_referenced", **rc.line_detection(sr_mask, damaged)})
    for thr in (0.2, 0.5, 0.8):
        det.append({**base, "threshold": thr, "detector": "published_CT", **rc.line_detection(rc.detected_line_mask(auto.quality, thr), damaged)})

    for src, m in masks.items():
        t0 = time.time()
        add("interp", src, rc.line_interpolate(obs, m), time.time() - t0)

    # Interpolation with the automatic mask at the other two thresholds (sensitivity)
    for thr in (0.2, 0.8):
        m = rc.detected_line_mask(auto.quality, thr)
        add("interp", f"auto_q{thr:.1f}", rc.line_interpolate(obs, m), 0.0)

    for key, fn in BASELINES.items():
        kw = PARAMS.get(key, {})
        for src, m in (("blind", None), ("auto", masks["auto"]), ("auto_sr", sr_mask), ("true", masks["true"])):
            if m is not None and not np.asarray(m).any():
                m = None
            t0 = time.time()
            pred = fn(obs, m, **kw)
            add(key, src, pred, time.time() - t0)
    return rows, det


def items():
    for si, surface in enumerate(cb.SURFACES):
        for ci, spec in enumerate(cb.CASES):
            yield (f"{surface}__{spec['name']}", surface, spec, cb.BASE_SEED + 1000 * si + ci)


def main():
    n, bad = cb.verify_against_manifest()
    assert not bad, bad
    print(f"benchmark regenerated: {n} cases, all hashes match")
    started = time.time()
    rows, det = [], []
    with ProcessPoolExecutor(max_workers=int(os.getenv("SPM_WORKERS", "2"))) as ex:
        for r, d in ex.map(one_case, list(items())):
            rows += r; det += d
            print(f"  {r[0]['case_id']}  ({time.time() - started:.0f} s)", flush=True)
    frame = pd.DataFrame(rows)
    frame.to_csv(OUT / "m07_crash_benchmark.csv", index=False)
    pd.DataFrame(det).to_csv(OUT / "m07_crash_detection.csv", index=False)
    print(f"wrote {len(frame)} rows in {time.time() - started:.0f} s")


if __name__ == "__main__":
    main()
