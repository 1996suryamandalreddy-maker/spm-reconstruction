"""Total-variation denoising and inpainting (Rudin, Osher & Fatemi, ref 62).

Two solvers share one entry point.  Without a mask the problem is the plain
ROF model

    min_u  1/2 ||u - f||^2 + lambda TV(u)

solved with Chambolle's (2004) dual projection.  With a mask the data term is
switched off inside the hole,

    min_u  1/2 ||sqrt(W) (u - f)||^2 + lambda TV_eps(u),   W = 0 on failed pixels,

which is the standard TV-inpainting formulation and is solved by gradient
descent on the epsilon-smoothed total variation.  Both return the estimate on
the full grid.
"""

from __future__ import annotations

import numpy as np


def _grad(u):
    gy = np.zeros_like(u)
    gx = np.zeros_like(u)
    gy[:-1, :] = u[1:, :] - u[:-1, :]
    gx[:, :-1] = u[:, 1:] - u[:, :-1]
    return gy, gx


def _div(py, px):
    d = np.zeros_like(py)
    d[0, :] = py[0, :]
    d[1:-1, :] = py[1:-1, :] - py[:-2, :]
    d[-1, :] = -py[-2, :]
    e = np.zeros_like(px)
    e[:, 0] = px[:, 0]
    e[:, 1:-1] = px[:, 1:-1] - px[:, :-2]
    e[:, -1] = -px[:, -2]
    return d + e


def tv_reconstruct(observed, mask=None, weight=0.03, n_iter=300, tau=0.125,
                   inpaint_iter=1200, eps=1e-3, dt=0.10):
    f = np.asarray(observed, dtype=np.float64)
    if mask is None:
        return _chambolle(f, weight, n_iter, tau).astype(np.float32)

    trusted = ~np.asarray(mask, bool)
    u = _seed_hole(f, trusted)
    w = trusted.astype(float)
    for _ in range(inpaint_iter):
        gy, gx = _grad(u)
        norm = np.sqrt(gy ** 2 + gx ** 2 + eps ** 2)
        curvature = _div(gy / norm, gx / norm)
        u = u + dt * (weight * curvature - w * (u - f))
    return u.astype(np.float32)


def _chambolle(f, weight, n_iter, tau):
    """Chambolle's dual projection; tau <= 1/8 for the 4-neighbour scheme."""
    py = np.zeros_like(f)
    px = np.zeros_like(f)
    for _ in range(n_iter):
        gy, gx = _grad(_div(py, px) - f / weight)
        norm = np.sqrt(gy ** 2 + gx ** 2)
        scale = 1.0 + tau * norm
        py = (py + tau * gy) / scale
        px = (px + tau * gx) / scale
    return f - weight * _div(py, px)


def _seed_hole(f, trusted):
    """Fill untrusted pixels by linear interpolation down each column."""
    u = f.copy()
    rows = np.arange(u.shape[0])
    for x in range(u.shape[1]):
        good = trusted[:, x]
        if good.all():
            continue
        if not good.any():
            u[:, x] = f[trusted].mean() if trusted.any() else 0.0
            continue
        u[:, x] = np.interp(rows, rows[good], f[good, x])
    return u
