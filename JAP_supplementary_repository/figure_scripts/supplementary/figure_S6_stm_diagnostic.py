"""Supplementary Figure S6: qualitative M07 diagnostic for one STM acquisition.

Reconstructs the Si100-Ge-3 image (``data/stm_corrupt/raw/``) with the primary
model M07 = (S2, CT, G0, P1) and shows, over the same field of view, the raw
image, the reconstruction, the observation-quality map the filter used and the
relative posterior uncertainty.  No clean ground truth exists for this image,
so the quality and uncertainty panels indicate model confidence, not
reconstruction error.  The recomputed reconstruction is checked against the
stored array in ``data/stm_corrupt/kalman_results/``.

    python figure_scripts/supplementary/figure_S6_stm_diagnostic.py   # reads data/stm_corrupt/

Writes figures/sources/figure_S6.pdf (vector master) and figures/sources/figure_S6.png.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "analysis"), str(ROOT / "figure_scripts")]
import _compat  # noqa: F401
import figure_style as S  # noqa: E402
import stm_lattice as L  # noqa: E402
from spm_reconstruct import get_model  # noqa: E402
from spm_data.types import ScanData  # noqa: E402

DATASET = "Si100-Ge-3"
MODEL_ID = "(S2, CT, G0, P1)"          # primary model M07
MODEL_TAG = "M07_S2_CT_G0_P1"
OUT = ROOT / "figures" / "sources"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--experimental-root", type=Path, default=ROOT,
                        help="folder holding data/stm_corrupt (default: this repository)")
    args = parser.parse_args()
    L.IMAGE_DIR = args.experimental_root / "data" / "stm_corrupt" / "raw"
    L.RESULT_DIR = args.experimental_root / "data" / "stm_corrupt" / "kalman_results"

    raw = np.asarray(L.load_raw(DATASET), float)
    low, high = np.percentile(raw, [0.1, 99.9])
    scale = max(high - low, 1e-12)
    norm = np.clip((raw - low) / scale, 0.0, 1.0).astype(np.float32)
    result = get_model(MODEL_ID).reconstruct(
        ScanData(forward=norm, Ny=norm.shape[0], Nx=norm.shape[1]))
    recon = np.asarray(result.reconstructed, float) * scale + low
    quality = np.asarray(result.quality, float)
    uncertainty = np.asarray(result.uncertainty, float)

    stored = L.load_kalman(DATASET, MODEL_TAG)
    corr = np.corrcoef(np.asarray(result.reconstructed, float).ravel(),
                       np.asarray(stored, float).ravel())[0, 1]
    print(f"correlation with stored {MODEL_TAG} array: {corr:.6f}")

    lo, hi = np.percentile(raw, [1, 99])
    fig, axes = plt.subplots(1, 4, figsize=(13, 3.4), constrained_layout=True)
    panels = [
        (raw, f"Raw {DATASET}", "gray", lo, hi),
        (recon, "M07 primary P1 reconstruction", "gray", lo, hi),
        (quality, "Quality", "viridis", 0.0, 1.0),
        (uncertainty, "Relative uncertainty", "magma", 0.0, np.percentile(uncertainty, 99)),
    ]
    for ax, (image, title, cmap, vmin, vmax) in zip(axes, panels):
        ax.imshow(image, cmap=cmap, vmin=vmin, vmax=vmax, interpolation="nearest")
        ax.set_title(title)
        ax.set_axis_off()
    fig.suptitle("STM reconstruction diagnostic: Si100-Ge-3 (no pixelwise ground truth)")

    OUT.mkdir(parents=True, exist_ok=True)
    png, pdf = S.save(fig, OUT / "figure_S6")
    print("wrote", pdf.relative_to(ROOT).as_posix(), "and", png.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    main()
