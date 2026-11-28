"""Shared helpers for the analyses added in response to the reviewers.

Everything here wraps the published estimator code in ``spm_reconstruct``
without modifying it.  The functions are:

``run_m07(scan, quality=None, params=None)``
    Primary M07 (S2, CT, G0, P1).  With ``quality=None`` it is the published
    model, unchanged.  With an explicit quality map it runs the same S2
    forward Kalman filter and RTS smoother on that map (the "known-mask"
    mode): the CT detector and the tip rescoring are bypassed, nothing else
    changes.

``line_interpolate(image, mask)``
    The simplest repair the reviewer asked about: every masked pixel is
    replaced by linear interpolation along the slow-scan axis between the
    nearest unmasked pixels of the same fast-axis column (nearest-value
    extrapolation at the image border).  No denoising is applied to unmasked
    pixels.

``detected_line_mask(quality, threshold)``
    Turns M07's own line quality into a binary failed-line mask.

``score(...)``
    Damaged-region and intact-region metrics used throughout.
"""

from __future__ import annotations

import numpy as np

import _compat  # noqa: F401
from spm_data.types import ScanData
from spm_eval.metrics import psd_rmse, ssim
from spm_reconstruct import get_model
from spm_reconstruct._base import (DEFAULTS_CT, DEFAULTS_S2, kalman_backward,
                                   kalman_forward, make_A_s2, make_C,
                                   make_P0_s2, make_Q_s2)

M07_ID = "(S2, CT, G0, P1)"
M01_ID = "(S2, C0, G0, P1)"
DEFAULT_LINE_THRESHOLD = 0.5


def m07_params(**overrides):
    p = {**DEFAULTS_S2, **DEFAULTS_CT}
    p.update(overrides)
    return p


def run_m07(scan, quality=None, params=None):
    """Run M07.  ``quality`` (Ny, Nx) switches to the supplied-quality mode."""
    params = dict(params or {})
    if quality is None:
        return get_model(M07_ID, params=params).reconstruct(scan)
    p = m07_params(**params)
    if "burn_in" not in params:
        p["burn_in"] = max(25, int(0.10 * scan.Ny))
    A, C, Q, P0 = make_A_s2(), make_C(2), make_Q_s2(p), make_P0_s2()
    R = np.array([[p["sigma_meas"] ** 2]])
    q = np.clip(np.asarray(quality, dtype=np.float32), 0.0, 1.0)
    xf, Pf, xp, Pp, mon = kalman_forward(scan.forward, q, A, C, Q, R, P0,
                                         p["burn_in"], p["alpha_R"])
    xs, Ps, sc = kalman_backward(xf, Pf, xp, Pp, A)

    class _R:  # minimal result object with the attributes used here
        pass

    r = _R()
    r.reconstructed = xs[:, :, 0].astype(np.float32)
    r.uncertainty = np.sqrt(np.abs(Ps[:, :, 0, 0])).astype(np.float32)
    r.quality = q
    r.innovation_rms = mon["innov_rms"]
    r.rts_correction = sc
    return r


def single_pass(image, truth=None, mask=None):
    image = np.asarray(image, dtype=np.float32)
    return ScanData(forward=image, backward=None, Ny=image.shape[0], Nx=image.shape[1],
                    true_surface=None if truth is None else np.asarray(truth, np.float32),
                    artifact_mask=None if mask is None else np.asarray(mask, np.float32))


def detected_line_mask(quality, threshold=DEFAULT_LINE_THRESHOLD):
    """Lines whose (linewise) M07 quality falls below ``threshold``."""
    q_line = np.asarray(quality, float).mean(axis=1)
    bad = q_line < threshold
    return np.repeat(bad[:, None], np.asarray(quality).shape[1], axis=1)


def line_interpolate(image, mask):
    """Linear interpolation along the slow axis over masked pixels, per column."""
    z = np.asarray(image, dtype=np.float64).copy()
    m = np.asarray(mask, bool)
    if not m.any():
        return z
    ny = z.shape[0]
    rows = np.arange(ny)
    for x in np.where(m.any(axis=0))[0]:
        good = ~m[:, x]
        if good.sum() == 0:
            continue  # nothing to interpolate from in this column
        z[~good, x] = np.interp(rows[~good], rows[good], z[good, x])
    return z


def region_rmse(pred, truth, region):
    region = np.asarray(region, bool)
    if not region.any():
        return np.nan
    d = np.asarray(pred, float)[region] - np.asarray(truth, float)[region]
    return float(np.sqrt(np.mean(d ** 2)))


def score(pred, truth, observed, damaged, sigma_noise):
    """Damaged-region error and unintended change in the intact region.

    ``damaged`` is the true failure mask of the pass that was reconstructed.
    ``intact_rmse_change`` is RMSE(pred) - RMSE(observed) on intact pixels:
    negative = the method also denoised the intact region, positive = it
    damaged it.  ``intact_altered_frac`` is the fraction of intact pixels
    whose absolute error exceeds 3 sigma_noise (for the unprocessed input this
    is ~0.27 % by construction of Gaussian noise).  ``intact_change_rms`` is the
    RMS of pred - observed on intact pixels, i.e. how much the method moved
    the data it should have trusted (pure noise removal gives ~sigma_noise).
    """
    pred = np.asarray(pred, float)
    truth = np.asarray(truth, float)
    observed = np.asarray(observed, float)
    damaged = np.asarray(damaged, bool)
    intact = ~damaged
    tol = 3.0 * sigma_noise
    out = {
        "rmse_damaged": region_rmse(pred, truth, damaged),
        "rmse_intact": region_rmse(pred, truth, intact),
        "intact_rmse_change": region_rmse(pred, truth, intact) - region_rmse(observed, truth, intact),
        "intact_altered_frac": float(np.mean(np.abs(pred - truth)[intact] > tol)),
        "intact_change_rms": float(np.sqrt(np.mean((pred - observed)[intact] ** 2))),
        "global_rmse": float(np.sqrt(np.mean((pred - truth) ** 2))),
        "global_ssim": float(ssim(pred, truth)),
        "psd_error": float(psd_rmse(pred, truth)),
    }
    return out


def line_detection(pred_line_mask, true_mask):
    """Line-level precision/recall of a detected failed-line mask."""
    p = np.asarray(pred_line_mask, bool).any(axis=1)
    t = np.asarray(true_mask, bool).any(axis=1)
    tp = int((p & t).sum()); fp = int((p & ~t).sum()); fn = int((~p & t).sum())
    tn = int((~p & ~t).sum())
    return {"lines_true": int(t.sum()), "lines_flagged": int(p.sum()), "tp": tp, "fp": fp,
            "fn": fn, "tn": tn,
            "recall": tp / max(tp + fn, 1) if t.any() else np.nan,
            "precision": tp / max(tp + fp, 1) if p.any() else np.nan,
            "false_flag_rate": fp / max(fp + tn, 1)}


# ── Self-referenced (scale-free) thresholds: reviewer 2, comment 4 ────────────
#
# The published CT detector compares three line statistics with absolute
# thresholds expressed in normalised height units (theta_c = 0.30,
# theta_o = 0.20, tau_cons = 0.25).  Their meaning therefore changes with the
# normalisation, the scan size (how much of the dynamic range one feature
# occupies) and the noise level.  The option below re-expresses each statistic
# as a robust z-score against the distribution of the same statistic over all
# lines of the image being reconstructed:
#
#     z_k = (F_k - median_j F_j) / (1.4826 MAD_j F_j + floor)
#     q_k = sigmoid(-a (z_k - z0))
#
# so a line is down-weighted only when it is an outlier relative to the other
# lines of the same scan.  It needs no reference image and is invariant to any
# affine height normalisation.  z0 and a are the only settings; the floor keeps
# the scale finite on images whose lines are nearly identical.  The tip-change
# factor is already relative (innovation RMS / its own post-burn-in level) and
# is unchanged.  The assumption it introduces is that fewer than half of the
# lines are corrupted.

ROBUST_DEFAULTS = dict(z0=6.0, a=1.5, floor_frac=0.05)


def _robust_z(values, floor_frac, z_clip=None, n_iter=3):
    """Robust z-score; with ``z_clip`` the centre and scale are re-estimated
    after excluding values above ``z_clip`` (iterative clipping), so that the
    reference distribution is not inflated when many lines are corrupted."""
    v = np.asarray(values, float)
    keep = np.isfinite(v)
    for _ in range(n_iter if z_clip is not None else 1):
        ref = v[keep]
        med = float(np.median(ref))
        mad = 1.4826 * float(np.median(np.abs(ref - med)))
        scale = mad + floor_frac * abs(med) + 1e-12
        z = (v - med) / scale
        if z_clip is None:
            break
        new_keep = np.isfinite(v) & (z <= z_clip)
        if new_keep.sum() < 0.5 * np.isfinite(v).sum() or np.array_equal(new_keep, keep):
            break
        keep = new_keep
    return z


def line_statistics(obs, accepted=None):
    """The three CT line statistics D_k, O_k and the consistency MSD_k.

    With ``accepted`` (bool per line) the consistency reference is the mean
    of up to five previous *accepted* lines, so that one corrupted line does
    not contaminate the reference for the lines that follow it.
    """
    obs = np.asarray(obs, float)
    ny = obs.shape[0]
    D = np.mean(np.abs(obs - np.median(obs, axis=1, keepdims=True)), axis=1)
    O = np.std(np.diff(obs, axis=1), axis=1)
    msd = np.full(ny, np.nan)
    hist = []
    for k in range(ny):
        if len(hist) >= 2:
            msd[k] = np.mean((obs[k] - np.mean(obs[hist[-5:]], axis=0)) ** 2)
        if accepted is None or accepted[k]:
            hist.append(k)
    return D, O, msd


def build_quality_robust(obs, z0=None, a=None, floor_frac=None):
    p = dict(ROBUST_DEFAULTS)
    p.update({k: v for k, v in dict(z0=z0, a=a, floor_frac=floor_frac).items() if v is not None})
    sig = lambda z: 1.0 / (1.0 + np.exp(-np.clip(z, -50, 50)))
    D, O, _ = line_statistics(obs)
    # Only excess (upper-tail) values are suspicious for all three statistics.
    qD = sig(-p["a"] * (_robust_z(D, p["floor_frac"], p["z0"]) - p["z0"]))
    qO = sig(-p["a"] * (_robust_z(O, p["floor_frac"], p["z0"]) - p["z0"]))
    _, _, msd = line_statistics(obs, accepted=(qD * qO) >= 0.5)
    zc = np.zeros_like(D)
    ok = np.isfinite(msd)
    zc[ok] = _robust_z(msd[ok], p["floor_frac"], p["z0"])
    qC = np.where(ok, sig(-p["a"] * (zc - p["z0"])), 1.0)
    q = (qD * qO * qC).astype(np.float32)
    return np.repeat(q[:, None], np.asarray(obs).shape[1], axis=1)


def run_m07_robust(scan, params=None, robust=None):
    """M07 with the self-referenced line thresholds; everything else unchanged."""
    from spm_reconstruct._base import update_tip_scores
    p = m07_params(**(params or {}))
    if "burn_in" not in (params or {}):
        p["burn_in"] = max(25, int(0.10 * scan.Ny))
    A, C, Q, P0 = make_A_s2(), make_C(2), make_Q_s2(p), make_P0_s2()
    R = np.array([[p["sigma_meas"] ** 2]])
    q = build_quality_robust(scan.forward, **(robust or {}))
    xf, Pf, xp, Pp, mon = kalman_forward(scan.forward, q, A, C, Q, R, P0, p["burn_in"], p["alpha_R"])
    q = update_tip_scores(q, mon["innov_rms"], p, p["burn_in"])
    xf, Pf, xp, Pp, mon = kalman_forward(scan.forward, q, A, C, Q, R, P0, p["burn_in"], p["alpha_R"])
    xs, Ps, sc = kalman_backward(xf, Pf, xp, Pp, A)

    class _R:
        pass

    r = _R()
    r.reconstructed = xs[:, :, 0].astype(np.float32)
    r.uncertainty = np.sqrt(np.abs(Ps[:, :, 0, 0])).astype(np.float32)
    r.quality = q
    r.innovation_rms = mon["innov_rms"]
    r.rts_correction = sc
    return r


def restore_intact(reconstructed, observed, line_mask):
    """Detect-and-replace: keep the measurement on lines the detector accepted."""
    out = np.asarray(observed, float).copy()
    m = np.asarray(line_mask, bool)
    out[m] = np.asarray(reconstructed, float)[m]
    return out


def estimate_process_scale(obs, line_quality=None, accept=0.5):
    """Reference-free estimate of the per-line height change (normalised units).

    Robust standard deviation (1.4826 x MAD) of slow-axis increments
    y[k, x] - y[k-1, x], pooled over consecutive line pairs that are both
    accepted (line quality >= ``accept``).  It contains the measurement noise
    (variance 2 sigma_n^2) as well as genuine line-to-line change, and is used
    as an order-of-magnitude setting for sigma_s, not as an exact Q.
    """
    obs = np.asarray(obs, float)
    d = np.diff(obs, axis=0)
    if line_quality is not None:
        ql = np.asarray(line_quality, float)
        ql = ql.mean(axis=1) if ql.ndim == 2 else ql
        ok = (ql[1:] >= accept) & (ql[:-1] >= accept)
        if ok.sum() >= 5:
            d = d[ok]
    med = np.median(d)
    return float(1.4826 * np.median(np.abs(d - med)))


def run_m07_adaptive(scan, robust_thresholds=True, data_driven_q=True, q_factor=1.0, params=None):
    """M07 with the two reference-free settings proposed for new samples.

    1. self-referenced line thresholds (``build_quality_robust``);
    2. sigma_s set from the image's own slow-axis increments
       (``estimate_process_scale`` x ``q_factor``), sigma_sk = sigma_s / 2
       (the published ratio 0.010 / 0.020).
    """
    params = dict(params or {})
    if data_driven_q:
        q0 = build_quality_robust(scan.forward) if robust_thresholds else None
        if q0 is None:
            from spm_reconstruct._base import build_quality_ct
            q0 = build_quality_ct(scan.forward, m07_params())
        s = max(q_factor * estimate_process_scale(scan.forward, q0), 1e-3)
        params.update(sigma_s=s, sigma_sk=0.5 * s)
    if robust_thresholds:
        r = run_m07_robust(scan, params=params)
    else:
        r = run_m07(scan, params=params)
    r.params = params
    return r
