"""Optional SciPy shim.

The repository modules import three small SciPy helpers.  On a machine with
SciPy installed this file does nothing at all.  Where SciPy is unavailable it
registers pure-NumPy stand-ins under the ``scipy`` name *before* the repository
packages are imported, so nothing in ``spm_data``/``spm_eval`` has to change.

Import this module first, then the repository packages.
"""

from __future__ import annotations

import sys
import types

import numpy as np


def _gaussian_kernel(sigma: float, truncate: float = 4.0) -> np.ndarray:
    radius = max(1, int(truncate * float(sigma) + 0.5))
    x = np.arange(-radius, radius + 1, dtype=float)
    k = np.exp(-0.5 * (x / float(sigma)) ** 2)
    return k / k.sum()


def gaussian_filter1d(inp, sigma, axis=-1, mode="reflect", cval=0.0,
                      truncate=4.0):
    """Reflect-padded 1-D Gaussian convolution (matches SciPy's default mode)."""
    arr = np.asarray(inp, dtype=float)
    if sigma <= 0:
        return arr.copy()
    k = _gaussian_kernel(sigma, truncate)
    pad = (len(k) - 1) // 2
    moved = np.moveaxis(arr, axis, -1)
    flat = moved.reshape(-1, moved.shape[-1])
    # SciPy's "reflect" boundary is (d c b a | a b c d | d c b a), which NumPy
    # spells "symmetric".  NumPy's own "reflect" is SciPy's "mirror".
    numpy_mode = {"reflect": "symmetric", "mirror": "reflect",
                  "nearest": "edge", "wrap": "wrap"}.get(mode, "symmetric")
    padded = np.pad(flat, ((0, 0), (pad, pad)), mode=numpy_mode)
    out = np.empty_like(flat)
    for i in range(flat.shape[0]):
        out[i] = np.convolve(padded[i], k, mode="valid")
    return np.moveaxis(out.reshape(moved.shape), -1, axis)


def gaussian_filter(inp, sigma, mode="reflect", cval=0.0, truncate=4.0):
    """Separable N-D Gaussian filter built from :func:`gaussian_filter1d`."""
    arr = np.asarray(inp, dtype=float)
    sigmas = [sigma] * arr.ndim if np.isscalar(sigma) else list(sigma)
    for axis, s in enumerate(sigmas):
        if s > 0:
            arr = gaussian_filter1d(arr, s, axis=axis, truncate=truncate)
    return arr


def erfinv(y):
    """Inverse error function via Newton refinement of Winitzki's approximation."""
    y = np.asarray(y, dtype=float)
    a = 0.147
    ln = np.log(np.clip(1.0 - y * y, 1e-300, None))
    t = 2.0 / (np.pi * a) + ln / 2.0
    x = np.sign(y) * np.sqrt(np.maximum(np.sqrt(t * t - ln / a) - t, 0.0))
    for _ in range(3):                       # Newton on erf(x) - y = 0
        err = np.vectorize(_erf)(x) - y
        x = x - err / (2.0 / np.sqrt(np.pi) * np.exp(-x * x))
    return x


def _erf(x: float) -> float:
    import math
    return math.erf(x)


def install() -> bool:
    """Register the shim if SciPy is missing.  Returns True when it was used."""
    try:
        import scipy.ndimage        # noqa: F401
        import scipy.special        # noqa: F401
        return False
    except Exception:
        pass

    scipy = types.ModuleType("scipy")
    ndimage = types.ModuleType("scipy.ndimage")
    special = types.ModuleType("scipy.special")

    ndimage.gaussian_filter1d = gaussian_filter1d
    ndimage.gaussian_filter = gaussian_filter
    special.erfinv = erfinv

    scipy.ndimage = ndimage
    scipy.special = special
    sys.modules.setdefault("scipy", scipy)
    sys.modules["scipy.ndimage"] = ndimage
    sys.modules["scipy.special"] = special
    return True


USING_SHIM = install()
