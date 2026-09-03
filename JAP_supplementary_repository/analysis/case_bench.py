"""Regenerate the notebook-07 synthetic crash benchmark, exactly.

``07_crash_ground_truth.ipynb`` writes only metric tables, not the arrays it
measured.  Comparing external baselines against the published Kalman numbers
therefore requires rebuilding the same images.  Every surface family, crash
mask and noise draw below is copied verbatim from that notebook, and
:func:`verify_against_manifest` re-checks each regenerated surface against the
``truth_sha256`` column of ``results/synthetic/case_manifest.csv``.

Nothing here writes into the original results; this module only reads them.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

import _compat  # noqa: F401  (registers the SciPy shim when needed)
from scipy.ndimage import gaussian_filter

from spm_data.surfaces import nanoparticle, rough, step_terrace
from spm_data.types import ScanData

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "results" / "synthetic" / "case_manifest.csv"

# ── Configuration, verbatim from notebook 07 ─────────────────────────────────
NY, NX = 96, 128
SIGMA_MEAS = 0.020
BASE_SEED = 70_700

SURFACES = (
    "smooth_red3_like",
    "terraces",
    "rough",
    "nanoparticles",
    "large_scale_plus_texture",
)

CASES = (
    {"name": "one_failed_line", "kind": "full_gap", "width": 1, "passes": "both"},
    {"name": "gap_2", "kind": "full_gap", "width": 2, "passes": "both"},
    {"name": "gap_4", "kind": "full_gap", "width": 4, "passes": "both"},
    {"name": "gap_8", "kind": "full_gap", "width": 8, "passes": "both"},
    {"name": "gap_16", "kind": "full_gap", "width": 16, "passes": "both"},
    {"name": "gap_32", "kind": "full_gap", "width": 32, "passes": "both"},
    {"name": "multiple_isolated", "kind": "isolated", "width": 1, "passes": "both"},
    {"name": "partial_line", "kind": "partial", "width": 6, "passes": "both"},
    {"name": "trace_only", "kind": "full_gap", "width": 8, "passes": "trace"},
    {"name": "retrace_only", "kind": "full_gap", "width": 8, "passes": "retrace"},
    {"name": "both_same_region", "kind": "partial", "width": 8, "passes": "both"},
    {"name": "clean", "kind": "clean", "width": 0, "passes": "none"},
)


def normalize(z):
    z = np.asarray(z, dtype=np.float64)
    lo, hi = np.percentile(z, [0.1, 99.9])
    return np.clip((z - lo) / max(hi - lo, 1e-12), 0, 1).astype(np.float32)


def make_surface_family(name, rng):
    if name == "smooth_red3_like":
        yy, xx = np.mgrid[0:NY, 0:NX]
        field = gaussian_filter(rng.normal(size=(NY, NX)), sigma=(18, 24))
        broad = 0.32 * np.sin(2 * np.pi * xx / (1.35 * NX) + 0.4)
        broad += 0.22 * np.cos(2 * np.pi * yy / (0.95 * NY) - 0.8)
        broad += 0.16 * ((xx / NX - 0.45) ** 2 - 0.6 * (yy / NY - 0.55) ** 2)
        return normalize(1.8 * field + broad)
    if name == "terraces":
        return step_terrace(NY, NX, rng, n_steps=7)
    if name == "rough":
        return rough(NY, NX, rng, beta=2.2)
    if name == "nanoparticles":
        base = nanoparticle(NY, NX, rng, n_particles=12, radius=0.055, height=0.35)
        return normalize(base + 0.04 * gaussian_filter(rng.normal(size=(NY, NX)), 1.2))
    if name == "large_scale_plus_texture":
        yy, xx = np.mgrid[0:NY, 0:NX]
        macro = (0.65 * np.sin(2 * np.pi * xx / (1.8 * NX))
                 + 0.45 * np.cos(2 * np.pi * yy / (1.3 * NY)))
        texture = rough(NY, NX, rng, beta=1.7).astype(float) - 0.5
        return normalize(macro + 0.38 * texture)
    raise KeyError(name)


def case_masks(spec):
    trace = np.zeros((NY, NX), dtype=np.float32)
    retrace = np.zeros_like(trace)
    regions = []
    center = NY // 2

    if spec["kind"] == "full_gap":
        a = center - spec["width"] // 2
        regions = [(a, a + spec["width"], 0, NX)]
    elif spec["kind"] == "isolated":
        lines = [NY // 5, NY // 3, NY // 2, 2 * NY // 3, 4 * NY // 5]
        regions = [(line, line + 1, 0, NX) for line in lines]
    elif spec["kind"] == "partial":
        a = center - spec["width"] // 2
        b = a + spec["width"]
        if spec["name"] == "both_same_region":
            x0, x1 = NX // 5, 4 * NX // 5
        else:
            x0, x1 = NX // 2, NX
        regions = [(a, b, x0, x1)]

    for a, b, x0, x1 in regions:
        if spec["passes"] in {"trace", "both"}:
            trace[a:b, x0:x1] = 1.0
        if spec["passes"] in {"retrace", "both"}:
            retrace[a:b, x0:x1] = 1.0
    return trace, retrace, regions


def corrupt_pass(clean, mask, rng):
    observed = clean + rng.normal(0, SIGMA_MEAS, clean.shape)
    count = int(mask.sum())
    if count:
        observed[mask > 0] = rng.uniform(-0.30, 1.35, count)
    return observed.astype(np.float32)


def make_case(surface_name, spec, seed):
    rng = np.random.default_rng(seed)
    truth = make_surface_family(surface_name, rng)
    trace_mask, retrace_mask, regions = case_masks(spec)
    trace = corrupt_pass(truth, trace_mask, np.random.default_rng(seed + 10_000))
    retrace = corrupt_pass(truth, retrace_mask, np.random.default_rng(seed + 20_000))
    union = np.maximum(trace_mask, retrace_mask)
    data = ScanData(
        forward=trace, backward=retrace, Ny=NY, Nx=NX,
        true_surface=truth, artifact_mask=union, seed=seed,
        meta={"surface_type": surface_name, "case": spec["name"]},
    )
    return data, trace_mask, retrace_mask, regions


def iter_cases():
    """Yield ``(case_id, surface, spec, seed, data, trace_mask, retrace_mask)``."""
    for surface_index, surface_name in enumerate(SURFACES):
        for case_index, spec in enumerate(CASES):
            seed = BASE_SEED + 1000 * surface_index + case_index
            data, trace_mask, retrace_mask, _ = make_case(surface_name, spec, seed)
            yield (f"{surface_name}__{spec['name']}", surface_name, spec, seed,
                   data, trace_mask, retrace_mask)


def verify_against_manifest():
    """Confirm every regenerated surface hashes to the published value."""
    manifest = pd.read_csv(MANIFEST).set_index("case_id")
    checked, mismatched = 0, []
    for case_id, _s, _spec, _seed, data, _tm, _rm in iter_cases():
        want = manifest.loc[case_id, "truth_sha256"]
        got = hashlib.sha256(data.true_surface.tobytes()).hexdigest()
        checked += 1
        if got != want:
            mismatched.append(case_id)
    return checked, mismatched


if __name__ == "__main__":
    n, bad = verify_against_manifest()
    print(f"regenerated {n} cases; hash mismatches: {len(bad)}")
    for case_id in bad:
        print("  MISMATCH", case_id)
