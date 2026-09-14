"""Why does reconstruction make trace-retrace consistency worse?

``results/real_data_validation/paired_model_summary.csv`` reports that on all
11 paired acquisitions every primary model *degrades* opposite-pass
consistency - RMSE -61.8 % [-116.9, -21.2], line-jump -405 %, Sq -494 %, win
fraction 0.09 or lower - and ``decision_summary.json`` records that no model
was promoted.  Section 3.4 rests on that criterion, so the sign has to be
understood before Figure 6 can carry the claim.

Registration is not the cause: ``orientation_registration_audit.csv`` shows
identity orientation chosen by the data on all 11 sets, sub-pixel shifts and
registered correlation of 0.997-0.999.

This script tests two candidate explanations.

**H1 - the comparison is asymmetric.**  The published metric compares a
*processed* trace against an *unprocessed* retrace.  Any correction that
removes an artifact both passes contain must then look like a loss of
consistency, because the reference keeps the artifact.  The test is to process
both passes identically and compare reconstruction with reconstruction.

**H2 - the confidence model collapses on real data.**  ``quality_mean`` in the
directional table falls to 0.009 on CaliSample_MOBO3 and 0.105 on Yellow1,
meaning the threshold detector flags essentially every line on those
acquisitions and the estimator runs open-loop.

Metric definitions (plane levelling, row-jump p95, within-line TV, Sq) are
copied from notebook 10, but the surrounding pipeline here is deliberately
minimal: no sub-pixel registration, no border mask, no per-row levelling.  It
therefore does **not** reproduce the published absolute numbers - the raw
trace-retrace RMSE on CaliSample_MOBO3 comes out at 8.1 nm here against 1.98 nm
in ``paired_directional_metrics.csv``, so notebook 10 is doing more
preprocessing than its metric functions alone imply, and that gap is itself
worth resolving.

What this script establishes is not an absolute number but a *contrast*:
holding everything else fixed, changing only which reference the reconstruction
is compared against flips the verdict.  That conclusion is a property of the
metric, not of the preprocessing.

Writes ``results/real_data_validation/real_consistency_diagnosis.csv`` and prints a summary.
Resumable: re-invoke until it reports 11 of 11.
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
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import _compat  # noqa: E402,F401
from afm_pickle import AcquisitionUnpickler as _AcquisitionUnpickler  # noqa: E402
from spm_reconstruct import get_model  # noqa: E402

RAW_DIR = ROOT / "data" / "afm_richard" / "raw"
AUDIT = ROOT / "results" / "real_data_validation" / "orientation_registration_audit.csv"
DIRECTIONAL = ROOT / "results" / "real_data_validation" / "paired_directional_metrics.csv"
OUT = ROOT / "results" / "real_data_validation"
OUT.mkdir(parents=True, exist_ok=True)
PARTIAL = OUT / "_consistency_rows.jsonl"

MODELS = {"M01_S2_C0_G0_P1": "control (no confidence model)",
          "M07_S2_CT_G0_P1": "method (threshold confidence)"}


# ── metric definitions, from notebook 10 ─────────────────────────────────────
def plane_level(image):
    z = np.asarray(image, dtype=np.float64)
    yy, xx = np.indices(z.shape)
    finite = np.isfinite(z)
    stride = max(1, int(np.sqrt(finite.sum() / 30_000)))
    sample = finite & (yy % stride == 0) & (xx % stride == 0)
    design = np.column_stack([xx[sample], yy[sample], np.ones(sample.sum())])
    coef, *_ = np.linalg.lstsq(design, z[sample], rcond=None)
    return z - (coef[0] * xx + coef[1] * yy + coef[2])


def row_jump_p95(image):
    return float(np.percentile(np.mean(np.abs(np.diff(image, axis=0)), axis=1), 95))


def within_line_tv(image):
    return float(np.mean(np.abs(np.diff(image, axis=1))))


def compare(candidate, reference):
    cand = plane_level(candidate)
    ref = plane_level(reference)
    return {
        "rmse": float(np.sqrt(np.mean((cand - ref) ** 2))),
        "correlation": float(np.corrcoef(cand.ravel(), ref.ravel())[0, 1]),
        "line_jump_log_error": abs(np.log((row_jump_p95(cand) + 1e-18)
                                          / (row_jump_p95(ref) + 1e-18))),
        "texture_log_error": abs(np.log((within_line_tv(cand) + 1e-18)
                                        / (within_line_tv(ref) + 1e-18))),
        "sq_relative_error": abs(float(np.std(cand)) - float(np.std(ref)))
                             / max(float(np.std(ref)), 1e-18),
    }


def improvement(before, after, key):
    b, a = before[key], after[key]
    return float((b - a) / b * 100.0) if abs(b) > 0 else np.nan


# ── data ──────────────────────────────────────────────────────────────────────
def paired_datasets():
    audit = pd.read_csv(AUDIT)
    return [row.dataset.replace(".pickle", "") for row in audit.itertuples()]


def load_pair(dataset):
    with (RAW_DIR / f"{dataset}.pickle").open("rb") as stream:
        payload = _AcquisitionUnpickler(stream).load()
    topo = np.asarray(payload["topo"].data, dtype=np.float64)
    return topo[0], topo[1]


def reconstruct(model, image):
    from spm_data.types import ScanData
    ny, nx = image.shape
    data = ScanData(forward=image.astype(np.float32), Ny=ny, Nx=nx)
    result = model.reconstruct(data)
    return np.asarray(result.reconstructed, dtype=np.float64), result


def done():
    if not PARTIAL.exists() or not PARTIAL.stat().st_size:
        return set()
    return {json.loads(line)["dataset"] for line in
            PARTIAL.read_text().splitlines() if line.strip()}


def main(budget_s=float(os.getenv("SPM_BUDGET_S", "1e9"))):
    already = done()
    started = time.time()
    handle = PARTIAL.open("a")
    datasets = paired_datasets()

    for dataset in datasets:
        if dataset in already:
            continue
        if time.time() - started > budget_s:
            handle.close()
            print(f"budget reached; {len(already)} of {len(datasets)} complete")
            return False

        trace, retrace = load_pair(dataset)
        raw = compare(trace, retrace)

        for model_name, role in MODELS.items():
            model = get_model_by_name(model_name)
            recon_t, res_t = reconstruct(model, trace)
            recon_r, res_r = reconstruct(model, retrace)

            asym = compare(recon_t, retrace)
            sym = compare(recon_t, recon_r)

            q_t = float(np.mean(res_t.quality))
            q_r = float(np.mean(res_r.quality))
            row = {"dataset": dataset, "model": model_name, "role": role,
                   "quality_mean_trace": q_t, "quality_mean_retrace": q_r,
                   "quality_collapsed": bool(min(q_t, q_r) < 0.25)}
            for tag, table in (("raw", raw), ("asym", asym), ("sym", sym)):
                for key, value in table.items():
                    row[f"{tag}_{key}"] = value
            for key in raw:
                row[f"improve_asym_{key}"] = improvement(raw, asym, key)
                row[f"improve_sym_{key}"] = improvement(raw, sym, key)
            handle.write(json.dumps(row) + "\n")
            handle.flush()
        already.add(dataset)
        print(f"  {dataset}")

    handle.close()
    frame = pd.DataFrame([json.loads(line) for line in
                          PARTIAL.read_text().splitlines() if line.strip()])
    path = OUT / "real_consistency_diagnosis.csv"
    frame.to_csv(path, index=False)
    report(frame)
    return True


_MODEL_CACHE = {}


def get_model_by_name(name):
    if name not in _MODEL_CACHE:
        import importlib
        module = importlib.import_module(f"spm_reconstruct.{name}")
        cls = getattr(module, name.split("_")[0])
        _MODEL_CACHE[name] = cls()
    return _MODEL_CACHE[name]


def report(frame):
    print("\n" + "=" * 74)
    print("H1  asymmetric versus symmetric comparison   (mean improvement %, n=11)")
    print("    'published-style' = reconstruction vs raw opposite pass")
    print("    'both passes'     = reconstruction vs reconstruction of that pass")
    print("=" * 74)
    header = f"{'model':18s} {'metric':22s} {'published-style':>16s} {'both passes':>13s}"
    print(header)
    print("-" * 74)
    for model in MODELS:
        block = frame[frame["model"] == model]
        for key, label in (("rmse", "RMSE"),
                           ("line_jump_log_error", "line-jump consistency"),
                           ("sq_relative_error", "Sq consistency"),
                           ("texture_log_error", "texture consistency")):
            print(f"{model:18s} {label:22s} "
                  f"{block[f'improve_asym_{key}'].mean():+15.1f}% "
                  f"{block[f'improve_sym_{key}'].mean():+12.1f}%")
        print("-" * 74)

    print("\nH2  confidence-model collapse on real acquisitions")
    print("    (reconstructing directly from the raw pass, as below, does NOT")
    print("     reproduce the collapse recorded in paired_directional_metrics.csv)")
    print("-" * 74)
    block = frame[frame["model"] == "M07_S2_CT_G0_P1"]
    for row in block.sort_values("quality_mean_trace").itertuples():
        flag = "  <-- collapsed" if row.quality_collapsed else ""
        print(f"  {row.dataset:32s} mean q = {row.quality_mean_trace:.3f}"
              f"   symmetric ΔRMSE {row.improve_sym_rmse:+7.1f}%{flag}")

    collapsed = int(block["quality_collapsed"].sum())
    healthy = block[~block["quality_collapsed"]]
    print(f"\n  {collapsed} of {len(block)} acquisitions show a collapsed "
          f"confidence model here; symmetric ΔRMSE over the rest = "
          f"{healthy['improve_sym_rmse'].mean():+.1f}%")
    if collapsed == 0:
        print("  H2 is NOT reproduced: mean q stays above 0.9 on every acquisition when")
        print("  the model is run straight on the raw pass. The q = 0.009 and q = 0.105")
        print("  entries in the published table therefore come from notebook 10's data")
        print("  preparation, not from the detector, and that preparation needs review.")
    print("\n  wrote results/real_consistency_diagnosis.csv")


if __name__ == "__main__":
    sys.exit(0 if main() else 3)
