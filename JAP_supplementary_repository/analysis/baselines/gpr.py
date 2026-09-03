"""Gaussian-process reconstruction (Rasmussen & Williams, ref 65).

Section 3.4 singles this baseline out because it is the one classical
comparator that also carries a probabilistic prior, and it has already been
used for sparsely sampled SPM.

A dense GP over a 96 x 128 grid would need a 12288 x 12288 solve.  The kernel
here is a separable RBF, so the prior covariance factorises as a Kronecker
product ``K = Ky (x) Kx`` and a matrix-vector product is two small matmuls:

    K vec(F) = vec(Ky F Kx)

Conditioning uses conjugate gradients on the *trusted* pixels only,

    (P K P + sigma^2 I) alpha = y,      mean = K P alpha,

with ``P`` the selection operator.  Down-weighting failed pixels with a huge
noise variance instead would leave a system with condition number ~1e9 that CG
cannot solve in any reasonable number of iterations - an easy mistake that
silently returns an over-smoothed image.

``return_std=True`` adds a Hutchinson estimate of the marginal posterior
standard deviation, so this baseline can also appear on the calibration panel.

The two length scales default to ``None``, meaning "estimate from this image".
A single global pair cannot serve both a smooth surface and a rough one, so
fixing them by a sweep would handicap the baseline; instead they are read off
the empirical autocorrelation of the trusted pixels along each axis, the same
way ``spm_reconstruct._base.estimate_ell`` sets the lateral kernel width for
the conditional-GP model.  The GP therefore has no tuned hyperparameter.
"""

from __future__ import annotations

import numpy as np


def _rbf(n, length_scale):
    idx = np.arange(n, dtype=float)
    d2 = (idx[:, None] - idx[None, :]) ** 2
    return np.exp(-0.5 * d2 / max(length_scale, 1e-6) ** 2)


def estimate_length_scale(image, trusted, axis, max_lag=48, min_ell=1.0,
                          max_ell=64.0):
    """RBF length scale from the mean autocorrelation along ``axis``.

    For an RBF kernel ``corr(d) = exp(-d^2 / 2 l^2)``, so the lag at which the
    autocorrelation crosses ``exp(-0.5)`` is the length scale.  Only lines that
    are entirely trusted contribute, and each is mean-removed first so that a
    slow ramp does not inflate the estimate.
    """
    a = np.asarray(image, float)
    if axis == 1:
        a, t = a, trusted
    else:
        a, t = a.T, trusted.T

    usable = [row for row, ok in zip(a, t) if ok.all()]
    if len(usable) < 3:
        # A full-width crash leaves no complete line in the slow direction.
        # Fall back to the longest contiguous span that is trusted everywhere.
        lo, hi = _longest_trusted_span(t)
        if hi - lo >= 8:
            usable = [row[lo:hi] for row in a]
        else:
            return 5.0
    n = min(len(row) for row in usable)
    lag_max = int(min(max_lag, n // 3))
    if lag_max < 2:
        return 5.0
    acc = np.zeros(lag_max + 1)
    used = 0
    for row in usable[:80]:
        d = row[:n] - row[:n].mean()
        full = np.correlate(d, d, "full")
        seg = full[len(full) // 2: len(full) // 2 + lag_max + 1]
        if seg[0] > 0:
            acc += seg / seg[0]
            used += 1
    if used == 0:
        return 5.0
    ac = acc / used
    threshold = float(np.exp(-0.5))
    below = np.nonzero(ac < threshold)[0]
    if below.size == 0:
        return float(max_ell)
    k = int(below[0])
    if k == 0:
        return float(min_ell)
    # linear interpolation between the bracketing lags
    y0, y1 = ac[k - 1], ac[k]
    frac = (y0 - threshold) / max(y0 - y1, 1e-12)
    return float(np.clip((k - 1) + frac, min_ell, max_ell))


def _longest_trusted_span(t):
    """Longest run of columns of ``t`` that are trusted in every row."""
    ok = t.all(axis=0)
    best = (0, 0)
    start = None
    for i, flag in enumerate(np.append(ok, False)):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            if i - start > best[1] - best[0]:
                best = (start, i)
            start = None
    return best


def gp_reconstruct(observed, mask=None, sigma=0.02, length_y=None, length_x=None,
                   amplitude=None, jitter=1e-8, n_iter=400, tol=1e-10,
                   return_std=False, n_probes=24, probe_seed=0):
    y = np.asarray(observed, dtype=np.float64)
    trusted = (np.ones_like(y, dtype=bool) if mask is None
               else ~np.asarray(mask, bool))
    if not trusted.any():
        out = np.zeros_like(y, dtype=np.float32)
        return (out, np.zeros_like(out)) if return_std else out

    offset = float(y[trusted].mean())
    amp = float(np.var(y[trusted])) if amplitude is None else float(amplitude)
    amp = max(amp, 1e-8)

    if length_x is None:
        length_x = estimate_length_scale(y, trusted, axis=1)
    if length_y is None:
        length_y = estimate_length_scale(y, trusted, axis=0)

    Ky = _rbf(y.shape[0], length_y) * amp
    Ky[np.diag_indices(y.shape[0])] += jitter
    Kx = _rbf(y.shape[1], length_x)

    sel = trusted.astype(float)
    target = np.where(trusted, y - offset, 0.0)

    def kmv(F):
        return Ky @ F @ Kx

    def amv(F):
        """(P K P + sigma^2 I) applied to a vector supported on trusted pixels."""
        F = F * sel
        return sel * kmv(F) + (sigma ** 2) * F

    alpha = _cg(amv, target, n_iter, tol) * sel
    mean = kmv(alpha) + offset

    if not return_std:
        return mean.astype(np.float32)

    # diag(K - K P (P K P + s^2 I)^-1 P K) by Hutchinson probing.
    rng = np.random.default_rng(probe_seed)
    prior_var = np.outer(np.diag(Ky), np.diag(Kx))
    acc = np.zeros_like(y)
    for _ in range(n_probes):
        z = rng.integers(0, 2, size=y.shape).astype(float) * 2.0 - 1.0
        kz = kmv(z)
        v = _cg(amv, sel * kz, n_iter, tol) * sel
        acc += z * kmv(v)
    reduction = np.clip(acc / n_probes, 0.0, None)
    var = np.maximum(prior_var - reduction, (0.05 * sigma) ** 2)
    return mean.astype(np.float32), np.sqrt(var).astype(np.float32)


def _cg(amv, b, n_iter, tol):
    x = np.zeros_like(b)
    r = b - amv(x)
    p = r.copy()
    rs = float((r * r).sum())
    b_norm = max(float((b * b).sum()), 1e-30)
    for _ in range(n_iter):
        if rs / b_norm < tol:
            break
        ap = amv(p)
        denom = float((p * ap).sum())
        if abs(denom) < 1e-30:
            break
        a = rs / denom
        x = x + a * p
        r = r - a * ap
        rs_new = float((r * r).sum())
        p = r + (rs_new / rs) * p
        rs = rs_new
    return x
