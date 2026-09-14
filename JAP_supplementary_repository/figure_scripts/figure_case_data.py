"""Frozen demonstration case shared by Figures 1c and 2c-d.

One synthetic step-terrace scan is corrupted with three crash events of
different width, then reconstructed twice with the repository's own primitives:

    S2  — 2-state constant-velocity model (h, dh/dk)
    S6  — 6-state geometric model, as used by M27

Both runs use the CT soft quality classifier, the forward Kalman pass with
online R estimation, and the RTS backward smoother.  Nothing here is drawn by
hand: every curve in Figure 2c-d comes out of this function.

The result is cached as an .npz so that the figure scripts are fast to re-run
and always show the identical case.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from spm_data.generator import make_scan
from spm_reconstruct._base import (
    DEFAULTS_CT,
    DEFAULTS_S2,
    DEFAULTS_S6_EXTRA,
    build_quality_ct,
    kalman_backward,
    kalman_forward,
    make_A_s2,
    make_A_s6,
    make_C,
    make_P0_s2,
    make_P0_s6,
    make_Q_s2,
    make_Q_s6,
)

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "figures" / "inputs" / "figure_02_crash_case.npz"

# Frozen case definition.
SEED = 16
NY, NX = 200, 64
SURFACE = "step_terrace"
BURN_IN = 8

# The generator works in normalised height units; the figures report nanometres
# using this full-scale conversion.  Changing it rescales the height axes only.
Z_RANGE_NM = 2.0
Z_OFFSET = 0.5

# Fast-scan column shown as the single-line trace in Figure 2c.
TRACE_COLUMN = 30


def _to_nm(h):
    return (np.asarray(h, dtype=float) - Z_OFFSET) * Z_RANGE_NM


def _run(obs, quality, order):
    """Forward Kalman + RTS smoother for a 2- or 6-state model."""
    params = {**DEFAULTS_S2, **DEFAULTS_S6_EXTRA, **DEFAULTS_CT}
    if order == 2:
        A, Q, P0 = make_A_s2(), make_Q_s2(params), make_P0_s2()
    elif order == 6:
        A, Q, P0 = make_A_s6(), make_Q_s6(params), make_P0_s6()
    else:
        raise ValueError(order)

    C = make_C(A.shape[0])
    R = np.array([[params["sigma_meas"] ** 2]])

    xf, Pf, xp, Pp, mon = kalman_forward(
        obs, quality, A, C, Q, R, P0, BURN_IN, params["alpha_R"]
    )
    xs, Ps, _ = kalman_backward(xf, Pf, xp, Pp, A)

    sigma_fwd = np.sqrt(np.abs(Pf[:, :, 0, 0]))
    sigma_smooth = np.sqrt(np.abs(Ps[:, :, 0, 0]))
    return dict(
        height_fwd=xf[:, :, 0],
        height_smooth=xs[:, :, 0],
        sigma_fwd=sigma_fwd,
        sigma_smooth=sigma_smooth,
        gain=mon["gain"],
    )


def gap_segments(mask_rows):
    """Contiguous runs of corrupted slow-scan lines, as (start, stop) pairs."""
    rows = np.flatnonzero(mask_rows)
    if rows.size == 0:
        return []
    segments, start, previous = [], rows[0], rows[0]
    for row in rows[1:]:
        if row != previous + 1:
            segments.append((int(start), int(previous)))
            start = row
        previous = row
    segments.append((int(start), int(previous)))
    return segments


def build_case(force: bool = False) -> dict:
    if CACHE.exists() and not force:
        with np.load(CACHE) as stored:
            return {key: stored[key] for key in stored.files}

    scan = make_scan(
        seed=SEED,
        Ny=NY,
        Nx=NX,
        surface_type=SURFACE,
        artifacts=["crash"],
        n_crashes=3,
        min_width=1,
        max_width=20,
        partial_prob=0.0,
    )
    params = {**DEFAULTS_S2, **DEFAULTS_CT}
    quality = build_quality_ct(scan.forward, params)

    s2 = _run(scan.forward, quality, order=2)
    s6 = _run(scan.forward, quality, order=6)

    case = dict(
        observed=scan.forward.astype(np.float32),
        truth=scan.true_surface.astype(np.float32),
        mask=scan.artifact_mask.astype(np.float32),
        quality=quality.astype(np.float32),
        s2_smooth=s2["height_smooth"].astype(np.float32),
        s2_sigma_smooth=s2["sigma_smooth"].astype(np.float32),
        s6_fwd=s6["height_fwd"].astype(np.float32),
        s6_sigma_fwd=s6["sigma_fwd"].astype(np.float32),
        s6_smooth=s6["height_smooth"].astype(np.float32),
        s6_sigma_smooth=s6["sigma_smooth"].astype(np.float32),
        gain=s6["gain"].astype(np.float32),
    )
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CACHE, **case)
    return case


if __name__ == "__main__":
    data = build_case(force=True)
    rows = data["mask"].any(axis=1)
    print("crash segments (line indices):", gap_segments(rows))
    print("line-mean quality inside gaps:",
          np.round(data["quality"][rows].mean(), 4))
    print("cache written to", CACHE)
