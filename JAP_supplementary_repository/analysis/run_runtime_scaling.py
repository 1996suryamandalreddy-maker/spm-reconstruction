"""Runtime scaling benchmark for the primary model M07 (S2, CT, G0, P1).

Added during pre-submission review to give the abstract's "computationally
lightweight and scales linearly with the number of image pixels" claim a
measured basis.

Deterministic: every scan is generated from a fixed seed, and the reported
statistic is the median of REPEATS timed reconstructions per image size.

Writes results/runtime_scaling.csv and prints a summary including a
log-log slope fit of runtime against pixel count.
"""
from __future__ import annotations

import csv
import platform
import sys
import time
from pathlib import Path

import _compat  # noqa: F401  (SciPy shim when SciPy is absent)
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from spm_data.generator import make_scan          # noqa: E402
from spm_reconstruct import get_model             # noqa: E402

SEED = 20260901
REPEATS = 5
SIZES = (48, 64, 96, 128, 181, 256)
MODEL_ID = "(S2, CT, G0, P1)"
OUT = ROOT / "results" / "runtime_scaling.csv"


def main() -> None:
    rows = []
    for n in SIZES:
        data = make_scan(seed=SEED, Ny=n, Nx=n, surface_type="sinusoidal",
                         artifacts=["crash"], sigma_meas=0.02)
        model = get_model(MODEL_ID)
        model.reconstruct(data)                    # warm-up, not timed
        times = []
        for _ in range(REPEATS):
            t0 = time.perf_counter()
            model.reconstruct(data)
            times.append(time.perf_counter() - t0)
        times = np.array(times, dtype=float)
        rows.append({
            "model": MODEL_ID,
            "Ny": n, "Nx": n, "pixels": n * n,
            "repeats": REPEATS,
            "median_s": float(np.median(times)),
            "min_s": float(times.min()),
            "max_s": float(times.max()),
            "iqr_s": float(np.percentile(times, 75) - np.percentile(times, 25)),
            "us_per_pixel": float(1e6 * np.median(times) / (n * n)),
            "seed": SEED,
        })
        print(f"N={n:4d} pixels={n*n:7d} median={rows[-1]['median_s']:8.4f}s "
              f"us/px={rows[-1]['us_per_pixel']:7.2f}")

    px = np.array([r["pixels"] for r in rows], float)
    t = np.array([r["median_s"] for r in rows], float)
    slope, intercept = np.polyfit(np.log(px), np.log(t), 1)
    print(f"\nlog-log slope (runtime vs pixels) = {slope:.4f}")
    print(f"us/pixel range = {min(r['us_per_pixel'] for r in rows):.2f} .. "
          f"{max(r['us_per_pixel'] for r in rows):.2f}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]) + [
            "loglog_slope", "python", "numpy", "platform", "processor"])
        writer.writeheader()
        for r in rows:
            r = dict(r)
            r.update(loglog_slope=slope,
                     python=platform.python_version(),
                     numpy=np.__version__,
                     platform=platform.platform(),
                     processor=platform.processor() or "unknown")
            writer.writerow(r)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
