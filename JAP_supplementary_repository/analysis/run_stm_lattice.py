"""Lattice-fidelity comparison on the six real corruptSTM acquisitions.

Evaluates the raw image, the six single-pass Kalman reconstructions already
stored in ``data/stm_corrupt/kalman_results/`` and the four classical baselines, using the
Fourier-space criteria in :mod:`stm_lattice`.

Baseline settings are the synthetic-benchmark ones rescaled to each image's own
noise level: the noise is estimated per image from the along-row second
difference, and the two regularisation strengths that scale linearly with noise
(TV weight, CS threshold) are scaled by the ratio to the synthetic tuning noise.
Non-local means takes the estimated noise directly; the GP reads its length
scales off the image, as it does everywhere else.  No baseline is tuned on
these images.

Writes ``results/stm_lattice/stm_lattice_metrics.csv``.  Resumable.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import stm_lattice as L  # noqa: E402
from baselines import BASELINES, LABELS  # noqa: E402

OUT = ROOT / "results" / "stm_lattice"
OUT.mkdir(parents=True, exist_ok=True)
PARTIAL = OUT / "_stm_rows.jsonl"

# Noise level of the fused synthetic images the baselines were tuned on:
# sigma_meas = 0.020, halved in variance by trace/retrace averaging.
TUNING_SIGMA = 0.020 / np.sqrt(2.0)
SYNTHETIC_PARAMS = {"tv": {"weight": 0.002}, "nlm": {"h_factor": 2.2},
                    "cs": {"lam": 0.032}, "gp": {}}


def baseline_params(key, sigma):
    scale = sigma / TUNING_SIGMA
    params = dict(SYNTHETIC_PARAMS[key])
    if key == "tv":
        params["weight"] = SYNTHETIC_PARAMS["tv"]["weight"] * scale
    elif key == "cs":
        params["lam"] = SYNTHETIC_PARAMS["cs"]["lam"] * scale
    elif key == "nlm":
        params["sigma"] = sigma
    elif key == "gp":
        params["sigma"] = sigma
    return params


def done():
    if not PARTIAL.exists() or not PARTIAL.stat().st_size:
        return set()
    return {json.loads(line)["image"] for line in
            PARTIAL.read_text().splitlines() if line.strip()}


def main(budget_s=float(os.getenv("SPM_BUDGET_S", "1e9"))):
    already = done()
    started = time.time()
    handle = PARTIAL.open("a")

    for name in L.SCAN_NM:
        if name in already:
            continue
        if time.time() - started > budget_s:
            handle.close()
            print(f"budget reached; {len(already)} of {len(L.SCAN_NM)} complete")
            return False

        raw = L.load_raw(name)
        scan_nm = L.SCAN_NM[name]
        sigma = L.estimate_noise(raw)
        peaks = L.find_reference_peaks(raw, scan_nm)
        raw_stats = L.raw_statistics(raw, scan_nm, peaks)

        common = {"image": name, "surface": L.SURFACE[name],
                  "bias_V": L.BIAS_V[name], "scan_nm": scan_nm,
                  "pixels": int(raw.shape[0]), "noise_sigma": sigma,
                  "lattice_periods_nm": [round(float(p), 4)
                                         for p in raw_stats["periods_nm"]]}

        rows = [{**common, "method": "raw", "family": "Raw acquisition",
                 "kind": "input", "runtime_s": 0.0,
                 **L.evaluate(raw, raw, scan_nm, peaks, raw_stats)}]

        for model in L.KALMAN_MODELS:
            recon = L.load_kalman(name, model)
            rows.append({**common, "method": model,
                         "family": f"Kalman {model.split('_', 1)[1].replace('_', '-')}",
                         "kind": "kalman", "runtime_s": np.nan,
                         **L.evaluate(recon, raw, scan_nm, peaks, raw_stats)})

        for key, fn in BASELINES.items():
            params = baseline_params(key, sigma)
            t0 = time.time()
            recon = fn(raw, None, **params)
            rows.append({**common, "method": key, "family": LABELS[key],
                         "kind": "baseline", "runtime_s": time.time() - t0,
                         **L.evaluate(recon, raw, scan_nm, peaks, raw_stats)})

        for row in rows:
            handle.write(json.dumps(row) + "\n")
        handle.flush()
        already.add(name)
        print(f"  {name}  sigma={sigma:.5f}  {len(rows)} rows")

    handle.close()
    frame = pd.DataFrame([json.loads(line) for line in
                          PARTIAL.read_text().splitlines() if line.strip()])
    path = OUT / "stm_lattice_metrics.csv"
    frame.to_csv(path, index=False)
    print(f"wrote {path.name}  ({len(frame)} rows)")
    return True


if __name__ == "__main__":
    sys.exit(0 if main() else 3)
