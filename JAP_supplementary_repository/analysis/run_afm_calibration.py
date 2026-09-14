"""Calibration-grating metrology across every stored reconstruction.

Writes ``results/afm_calibration/afm_calibration_metrology.csv``: the raw trace, the raw
retrace where one exists, and each stored Kalman reconstruction, measured
against the 5 µm / 100 nm reference standard.

This is the only place in the real-data collection where *absolute* accuracy
can be checked; everywhere else the best available criterion is
self-consistency.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import _compat  # noqa: E402,F401
import afm_calibration as C  # noqa: E402
from baselines import BASELINES, LABELS  # noqa: E402

OUT = ROOT / "results" / "afm_calibration"
OUT.mkdir(parents=True, exist_ok=True)

TUNING_SIGMA = 0.020 / np.sqrt(2.0)


def estimate_noise(image):
    d2 = np.diff(np.asarray(image, float), n=2, axis=1)
    mad = np.median(np.abs(d2 - np.median(d2)))
    return float(1.4826 * mad / np.sqrt(6.0))


def baseline_params(key, image):
    """Baselines work on the normalised image, so scale by its own noise."""
    z = np.asarray(image, float)
    span = float(np.percentile(z, 99) - np.percentile(z, 1)) or 1.0
    sigma = estimate_noise(z) / span
    scale = sigma / TUNING_SIGMA
    if key == "tv":
        return {"weight": 0.002 * scale}, span
    if key == "cs":
        return {"lam": 0.032 * scale}, span
    if key == "nlm":
        return {"h_factor": 2.2, "sigma": sigma}, span
    return {"sigma": sigma}, span


def main():
    rows = []
    for dataset in C.CALIBRATION:
        trace, retrace, scan_um = C.load_raw(dataset)
        common = {"dataset": dataset, "scan_um": scan_um,
                  "pixels": int(trace.shape[0]),
                  "has_retrace": retrace is not None}

        rows.append({**common, "method": "raw trace", "kind": "input",
                     **C.measure(trace, scan_um)})
        if retrace is not None:
            rows.append({**common, "method": "raw retrace", "kind": "input",
                         **C.measure(retrace, scan_um)})

        for model in C.available_models(dataset):
            recon = C.load_reconstruction(dataset, model)
            rows.append({**common, "method": model,
                         "kind": "kalman-P2" if model in C.P2_MODELS else "kalman-P1",
                         **C.measure(recon, scan_um)})

        lo = float(np.percentile(trace, 1))
        for key, fn in BASELINES.items():
            params, span = baseline_params(key, trace)
            normalised = (trace - lo) / span
            recon = fn(normalised, None, **params) * span + lo
            rows.append({**common, "method": key, "kind": "baseline",
                         **C.measure(recon, scan_um)})

        print(f"  {dataset}: {len(C.available_models(dataset))} models + 4 baselines")

    frame = pd.DataFrame(rows)
    path = OUT / "afm_calibration_metrology.csv"
    frame.to_csv(path, index=False)
    print(f"\nwrote {path.name}  ({len(frame)} rows)")
    report(frame)


def report(frame):
    print("\n" + "=" * 78)
    print("Calibration grating: nominal pitch 5.000 µm, nominal step 100 nm")
    print("=" * 78)
    for dataset, block in frame.groupby("dataset", sort=False):
        raw = block[block["method"] == "raw trace"].iloc[0]
        print(f"\n{dataset}   raw trace: pitch {raw.pitch_um:.3f} µm, "
              f"step {raw.step_height_nm:.1f} nm, edge {raw.edge_width_um:.3f} µm, "
              f"terrace Sq {raw.terrace_sq_nm:.2f} nm")
        for row in block.itertuples():
            if row.method == "raw trace":
                continue
            print(f"   {row.method:20s} pitch {row.pitch_um:6.3f}  "
                  f"step {row.step_height_nm:7.2f} nm ({row.step_height_nm - raw.step_height_nm:+6.2f})  "
                  f"edge {row.edge_width_um:5.3f} µm  Sq {row.terrace_sq_nm:5.2f} nm")

    print("\n" + "-" * 78)
    print("Averages over the three acquisitions, relative to their own raw trace")
    print("-" * 78)
    base = frame[frame["method"] == "raw trace"].set_index("dataset")
    frame = frame.copy()
    frame["step_bias_nm"] = frame.apply(
        lambda r: r.step_height_nm - base.loc[r.dataset, "step_height_nm"], axis=1)
    frame["edge_change"] = frame.apply(
        lambda r: r.edge_width_um / base.loc[r.dataset, "edge_width_um"], axis=1)
    frame["sq_change"] = frame.apply(
        lambda r: r.terrace_sq_nm / base.loc[r.dataset, "terrace_sq_nm"], axis=1)
    summary = frame[frame["kind"] != "input"].groupby("method").agg(
        step_bias_nm=("step_bias_nm", "mean"),
        pitch_err_pct=("pitch_error_pct", "mean"),
        edge_x=("edge_change", "mean"),
        terrace_sq_x=("sq_change", "mean"),
        level_split=("level_split", "mean")).round(3)
    print(summary.to_string())


if __name__ == "__main__":
    main()
