"""Compressed-sensing reconstruction (Donoho, ref 64).

Recovers the surface from the trusted pixels only, under an l1-sparsity prior
on its 2-D DCT coefficients, using ISTA with FISTA acceleration:

    min_c  1/2 ||M (D^T c) - y||^2  +  lambda ||c||_1

``M`` selects the trusted pixels.  The DCT-II / DCT-III pair is built from
NumPy's FFT so the module carries no SciPy dependency, and the transform is
orthonormal, which fixes the ISTA step size at 1.
"""

from __future__ import annotations

import numpy as np


def _dct(x, axis):
    """Orthonormal DCT-II along ``axis`` via a 2N FFT."""
    x = np.moveaxis(np.asarray(x, dtype=float), axis, -1)
    n = x.shape[-1]
    ext = np.concatenate([x, x[..., ::-1]], axis=-1)
    spec = np.fft.rfft(ext, axis=-1)[..., :n]
    k = np.arange(n)
    out = np.real(spec * np.exp(-1j * np.pi * k / (2 * n)))
    out[..., 0] *= np.sqrt(1.0 / (4 * n))
    out[..., 1:] *= np.sqrt(1.0 / (2 * n))
    return np.moveaxis(out, -1, axis)


def _idct(c, axis):
    """Inverse of :func:`_dct` (orthonormal DCT-III)."""
    c = np.moveaxis(np.asarray(c, dtype=float), axis, -1).copy()
    n = c.shape[-1]
    c[..., 0] /= np.sqrt(1.0 / (4 * n))
    c[..., 1:] /= np.sqrt(1.0 / (2 * n))
    k = np.arange(n)
    spec = c * np.exp(1j * np.pi * k / (2 * n))
    full = np.concatenate([spec, np.zeros(spec.shape[:-1] + (n,), dtype=complex)],
                          axis=-1)
    rec = np.fft.irfft(np.concatenate(
        [full[..., :n + 1]], axis=-1), n=2 * n, axis=-1)[..., :n]
    return np.moveaxis(rec, -1, axis)


def dct2(x):
    return _dct(_dct(x, axis=0), axis=1)


def idct2(c):
    return _idct(_idct(c, axis=1), axis=0)


def cs_reconstruct(observed, mask=None, lam=0.004, n_iter=300, sigma=0.02):
    """Return the l1-DCT reconstruction of ``observed``.

    Without a mask every pixel is trusted and the method reduces to DCT
    soft-thresholding, the classical sparse denoiser.  With a mask the failed
    pixels carry no data term and are synthesised from the sparse prior.
    """
    y = np.asarray(observed, dtype=np.float64)
    trusted = (np.ones_like(y, dtype=bool) if mask is None
               else ~np.asarray(mask, bool))

    # A constant offset is not sparse in DCT; remove it and add it back.
    offset = float(y[trusted].mean()) if trusted.any() else 0.0
    target = np.where(trusted, y - offset, 0.0)

    c = np.zeros_like(y)
    z = c.copy()
    t = 1.0
    for _ in range(n_iter):
        residual = np.where(trusted, idct2(z) - target, 0.0)
        grad = dct2(residual)
        c_next = _soft(z - grad, lam)
        t_next = 0.5 * (1.0 + np.sqrt(1.0 + 4.0 * t * t))
        z = c_next + ((t - 1.0) / t_next) * (c_next - c)
        c, t = c_next, t_next

    return (idct2(c) + offset).astype(np.float32)


def _soft(x, lam):
    return np.sign(x) * np.maximum(np.abs(x) - lam, 0.0)
