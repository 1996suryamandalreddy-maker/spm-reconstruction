"""Supplementary Figure S5 - experimental paired-pass reconstruction workflow.

Shows the exploratory two-pass model M28 = (S6, CT, GC, P2) on the Red3 AFM
acquisition: the two acquired passes, the reconstructed height, the change the
reconstruction makes to the trace, the observation-quality map and the
posterior uncertainty.  M28 consumes both passes, so this is a paired-input
diagnostic and not held-out validation; the permitted reading is set out in
``docs/MODEL_SCOPE.md``.

Reads ``data/afm_richard/`` (raw pass pickle and the stored M28 arrays).
Writes ``figures/sources/figure_S5.{pdf,png}``.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "analysis"), str(ROOT / "figure_scripts")]
import figure_style as S  # noqa: E402
from afm_pickle import load_acquisition  # noqa: E402

DATASET = "250315_Red3_MOBO"
MODEL_TAG = "M28_S6_CT_GC_P2"        # exploratory dual-pass model
OUT = ROOT / "figures" / "sources"
OUT.mkdir(parents=True, exist_ok=True)


def build() -> None:
    richard = ROOT / "data" / "afm_richard"
    raw_path = richard / "raw" / f"{DATASET}.pickle"
    result_path = richard / "kalman_results" / f"{DATASET}_{MODEL_TAG}.npz"
    if not raw_path.exists() or not result_path.exists():
        raise FileNotFoundError("Frozen Red3 experimental artifacts are missing")

    # This is a trusted, repository-local acquisition artifact. Its topography
    # is NumPy-backed; an unrelated measured-signal field is torch-backed. The
    # custom unpickler replaces only that unused tensor with a placeholder.
    payload = load_acquisition(raw_path)
    topo = np.asarray(payload["topo"].data, dtype=np.float64)
    if topo.ndim != 3 or topo.shape[0] < 2 or not np.isfinite(topo[:2]).all():
        raise ValueError(f"Unexpected Red3 topography shape: {topo.shape}")
    trace_nm, retrace_nm = topo[0] * 1e9, topo[1] * 1e9

    with np.load(result_path, allow_pickle=False) as stored:
        result = {key: np.asarray(stored[key]) for key in stored.files}
    required = {"reconstructed", "uncertainty", "quality"}
    missing = required - set(result)
    if missing:
        raise ValueError(f"Frozen reconstruction is missing arrays: {sorted(missing)}")

    reconstruction_nm = result["reconstructed"] * 1e9
    uncertainty_nm = result["uncertainty"] * 1e9
    lo, hi = np.percentile(np.concatenate([trace_nm.ravel(), retrace_nm.ravel()]), [0.5, 99.5])
    difference = reconstruction_nm - trace_nm
    dlim = np.percentile(np.abs(difference), 99)

    fig, axes = plt.subplots(2, 3, figsize=(11.2, 6.8), constrained_layout=True)
    panels = [
        (trace_nm, "a  Acquired trace", "gray", lo, hi, "Height (nm)"),
        (retrace_nm, "b  Acquired retrace", "gray", lo, hi, "Height (nm)"),
        (reconstruction_nm, "c  Reconstructed surface", "gray", lo, hi, "Height (nm)"),
        (difference, "d  Reconstruction - trace", "coolwarm", -dlim, dlim, "Change (nm)"),
        (result["quality"], "e  Measurement quality", "viridis", 0, 1, "Quality"),
        (
            uncertainty_nm,
            "f  Posterior uncertainty",
            "magma",
            0,
            np.percentile(uncertainty_nm, 99),
            "Sigma (nm)",
        ),
    ]
    for ax, (image, title, cmap, vmin, vmax, label) in zip(axes.flat, panels):
        view = ax.imshow(image, cmap=cmap, vmin=vmin, vmax=vmax, aspect="equal")
        ax.set_title(title, loc="left")
        ax.set_axis_off()
        fig.colorbar(view, ax=ax, label=label, fraction=0.046, pad=0.02)

    fig.suptitle("Real-data paired-pass reconstruction and uncertainty", fontsize=12)
    png, pdf = S.save(fig, OUT / "figure_S5")
    print("wrote", pdf.name, "and", png.name)

if __name__ == "__main__":
    build()
