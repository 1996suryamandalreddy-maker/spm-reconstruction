"""Non-local means denoising and inpainting (Buades, Coll & Morel, ref 63).

Implemented with the shifted-difference formulation: for every offset in the
search window the squared difference image is box-filtered to give the patch
distance for all pixels at once, so the whole image is denoised with one pass
per offset instead of one pass per pixel.  Two running-sum box filters keep it
O(search^2 . N) in plain NumPy.

Passing ``mask`` excludes failed pixels from both the patch comparison and the
weighted average, which is the standard way to run NLM as an inpainter.
"""

from __future__ import annotations

import numpy as np


def _box_sum(a, radius):
    """Sum over a (2r+1)^2 window, edge-replicated, via cumulative sums."""
    pad = radius
    p = np.pad(a, pad, mode="edge")
    c = np.cumsum(np.cumsum(p, axis=0), axis=1)
    c = np.pad(c, ((1, 0), (1, 0)))
    size = 2 * radius + 1
    ny, nx = a.shape
    return (c[size:size + ny, size:size + nx] - c[0:ny, size:size + nx]
            - c[size:size + ny, 0:nx] + c[0:ny, 0:nx])


def _shift(a, dy, dx, fill):
    out = np.full_like(a, fill)
    ys = slice(max(0, dy), a.shape[0] + min(0, dy))
    yd = slice(max(0, -dy), a.shape[0] + min(0, -dy))
    xs = slice(max(0, dx), a.shape[1] + min(0, dx))
    xd = slice(max(0, -dx), a.shape[1] + min(0, -dx))
    out[yd, xd] = a[ys, xs]
    return out


def nlm_reconstruct(observed, mask=None, sigma=0.02, h_factor=1.15,
                    patch_radius=2, search_radius=6):
    """Return the non-local-means estimate of ``observed``.

    ``sigma`` is the assumed measurement noise; ``h_factor * sigma`` sets the
    exponential weight bandwidth, following the original filtering parameter.
    """
    f = np.asarray(observed, dtype=np.float64)
    valid = (np.ones_like(f) if mask is None
             else (~np.asarray(mask, bool)).astype(np.float64))

    h2 = (h_factor * sigma) ** 2
    npatch = (2 * patch_radius + 1) ** 2

    accum = np.zeros_like(f)
    wsum = np.zeros_like(f)

    for dy in range(-search_radius, search_radius + 1):
        for dx in range(-search_radius, search_radius + 1):
            shifted = _shift(f, dy, dx, fill=0.0)
            shifted_valid = _shift(valid, dy, dx, fill=0.0)

            pair = valid * shifted_valid
            diff2 = ((f - shifted) ** 2) * pair

            dist = _box_sum(diff2, patch_radius)
            count = np.maximum(_box_sum(pair, patch_radius), 1.0)
            dist = dist / count * npatch / npatch          # mean squared diff

            w = np.exp(-np.maximum(dist - 2.0 * sigma ** 2, 0.0) / h2)
            w = w * shifted_valid
            if dy == 0 and dx == 0:
                w = w * 0.0 + valid                        # self-weight = 1
            accum += w * shifted
            wsum += w

    out = np.where(wsum > 1e-9, accum / np.maximum(wsum, 1e-9), np.nan)

    if np.isnan(out).any():                                # fully isolated hole
        out = _column_fill(out, f, valid > 0)
    return out.astype(np.float32)


def _column_fill(out, f, trusted):
    rows = np.arange(out.shape[0])
    for x in range(out.shape[1]):
        bad = np.isnan(out[:, x])
        if not bad.any():
            continue
        good = (~bad) & trusted[:, x]
        if not good.any():
            out[bad, x] = np.nanmean(f[trusted]) if trusted.any() else 0.0
        else:
            out[:, x] = np.interp(rows, rows[good], out[good, x])
    return out
