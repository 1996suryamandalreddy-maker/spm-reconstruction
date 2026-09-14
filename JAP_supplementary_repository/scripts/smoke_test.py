from __future__ import annotations

import numpy as np
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
# analysis/_compat.py registers pure-NumPy stand-ins for the three SciPy
# helpers the package uses. It is a no-op when SciPy is installed, and it lets
# the smoke test run on a minimal environment.
sys.path.insert(0, str(ROOT / "analysis"))
import _compat  # noqa: E402,F401

from spm_data.generator import make_scan
from spm_reconstruct import get_model


def main() -> None:
    data = make_scan(
        seed=20260831,
        Ny=48,
        Nx=48,
        surface_type="sinusoidal",
        artifacts=["crash"],
        sigma_meas=0.02,
    )
    model = get_model("(S2, CT, G0, P1)")
    result = model.reconstruct(data)

    expected_shape = (48, 48)
    assert result.reconstructed.shape == expected_shape
    assert result.uncertainty.shape == expected_shape
    assert result.quality.shape == expected_shape
    assert np.isfinite(result.reconstructed).all()
    assert np.isfinite(result.uncertainty).all()
    assert np.isfinite(result.quality).all()
    assert np.min(result.quality) >= 0.0
    assert np.max(result.quality) <= 1.0
    assert np.min(result.uncertainty) >= 0.0
    assert result.model_id == "(S2, CT, G0, P1)"

    print("smoke_test=PASS")
    print(f"shape={expected_shape}")
    print(f"mean_quality={float(np.mean(result.quality)):.6f}")
    print(f"mean_relative_sigma={float(np.mean(result.uncertainty)):.6f}")


if __name__ == "__main__":
    main()
