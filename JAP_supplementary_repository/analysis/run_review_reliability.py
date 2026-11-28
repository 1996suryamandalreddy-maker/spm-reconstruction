"""Reviewer 2, comment 5: practical criteria for when a reconstruction is too
unreliable for quantitative use, and how to see what the algorithm changed.

Four tests, each for M07 with published settings ("published") and with the
self-referenced settings of Sec. S16 ("sr"):

1. Gap length relative to the slow-axis correlation length (crash benchmark,
   contiguous gaps of 1-32 lines, five surface families).  The correlation
   length l_y is estimated from the *observed* image only (accepted lines), so
   the criterion L / l_y can be evaluated without a reference.

2. Pixelwise decision with calibrated intervals (held-out test split of the
   calibration protocol; transfer to the crash benchmark).  A pixel is
   declared unreliable at tolerance tau when k_95 * sigma > tau, with k_95 the
   calibration-split multiplier of the same variant.  We report how often a
   pixel declared reliable nevertheless has |error| > tau.

3. Alteration map.  A = |reconstruction - measurement| / sigma_n, with the
   noise level sigma_n estimated from the data (robust fast-axis second
   differences on accepted lines).  Pixels with A > 3 are "substantially
   altered".  We report how well that map recovers the true damage and how
   much of the intact area it marks.

4. Persistent tip-state change (blur + offset that persists for all later
   lines, the spm_data tip-change model, one event, known line).  We report
   the post-event error, its coverage by the raw and calibrated intervals
   (i.e. whether sigma signals the bias), the line-quality response, and the
   detection of the event by a two-window change test on the fast-axis
   high-frequency statistic O_k, with false-alarm rates on clean and crash
   controls.

Outputs: results/review/reliability_*.csv
"""

from __future__ import annotations

import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter1d
from scipy.special import ndtri

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]

import case_bench as cb  # noqa: E402
import review_common as rc  # noqa: E402
import run_review_m07_calibration as cal  # noqa: E402
from run_review_sensitivity import make_cal_surface  # noqa: E402

OUT = ROOT / "results" / "review"
WORKERS = int(os.getenv("SPM_WORKERS", "2"))
VARIANTS = {"published": rc.run_m07, "sr": rc.run_m07_adaptive}
TOLS = (0.05, 0.075, 0.10, 0.15, 0.20)


# ── reference-free image statistics ──────────────────────────────────────────
def noise_sigma(obs, accepted):
    """Robust noise s.d. from fast-axis second differences on accepted lines."""
    d2 = np.diff(np.asarray(obs, float)[accepted], n=2, axis=1)
    return float(1.4826 * np.median(np.abs(d2 - np.median(d2))) / np.sqrt(6.0))


def slow_axis_corr_length(obs, accepted, max_lag=40):
    """Lag (lines) at which the slow-axis autocorrelation falls to 1/e.

    Each column is detrended (mean removed) using accepted lines only; the
    autocorrelation is averaged over columns and over pairs of accepted lines.
    """
    z = np.asarray(obs, float)
    ok = np.asarray(accepted, bool)
    zc = z - np.mean(z[ok], axis=0, keepdims=True)
    var = np.mean(zc[ok] ** 2)
    for lag in range(1, max_lag + 1):
        pair = ok[lag:] & ok[:-lag]
        if pair.sum() < 5:
            break
        r = np.mean(zc[lag:][pair] * zc[:-lag][pair]) / max(var, 1e-12)
        if r < np.exp(-1):
            return float(lag)
    return float(max_lag)


# ── 1 + 3: gap criterion and alteration map on the crash benchmark ───────────
def job_gap(item):
    case_id, surface, spec, seed = item
    d, tm, rm, _ = cb.make_case(surface, spec, seed)
    truth = np.asarray(d.true_surface, float); obs = np.asarray(d.forward, float)
    damaged = np.asarray(tm) > 0
    rows = []
    for v, fn in VARIANTS.items():
        r = fn(rc.single_pass(obs))
        ql = np.asarray(r.quality).mean(axis=1)
        acc = ql >= 0.5
        sn = noise_sigma(obs, acc)
        ly = slow_axis_corr_length(obs, acc)
        flagged_run = 0; run = 0
        for b in ~acc:
            run = run + 1 if b else 0
            flagged_run = max(flagged_run, run)
        A = np.abs(np.asarray(r.reconstructed, float) - obs) / max(sn, 1e-9)
        alt = A > 3.0
        rows.append(dict(case_id=case_id, surface=surface, case=spec["name"], gap=spec["width"], variant=v,
                         noise_est=sn, l_y_lines=ly, longest_flagged_run=flagged_run,
                         gap_over_ly=spec["width"] / ly,
                         rmse_damaged=rc.region_rmse(r.reconstructed, truth, damaged),
                         rmse_damaged_rel=(rc.region_rmse(r.reconstructed, truth, damaged)
                                           / max(float(np.std(truth)), 1e-9)) if damaged.any() else np.nan,
                         alteration_recall=float(alt[damaged].mean()) if damaged.any() else np.nan,
                         alteration_intact_frac=float(alt[~damaged].mean()),
                         alteration_intact_frac_accepted_lines=float(alt[~damaged & acc[:, None]].mean())))
    return rows


# ── 2: pixelwise decision with calibrated intervals ──────────────────────────
def job_pixel(args):
    variant, kind, item = args
    if kind == "heldout":
        split, si, name, b, gap = item
        seed = b + 100 * si
        tr, obs, mask = cal.cal_trace(name, seed, gap)
    else:
        case_id, surface, spec, seed = item
        d, tm, _, _ = cb.make_case(surface, spec, seed)
        tr, obs, mask = np.asarray(d.true_surface, float), np.asarray(d.forward, np.float32), np.asarray(tm) > 0
    r = VARIANTS[variant](rc.single_pass(obs))
    e = np.abs(np.asarray(r.reconstructed, float) - tr)
    s = np.asarray(r.uncertainty, float)
    return variant, kind, e.ravel(), s.ravel(), mask.ravel()


def pixel_decisions(results, k95):
    rows = []
    for (variant, kind), parts in results.items():
        e = np.concatenate([p[0] for p in parts]); s = np.concatenate([p[1] for p in parts])
        m = np.concatenate([p[2] for p in parts])
        for tol in TOLS:
            for region, use in (("all", np.ones_like(m)), ("damaged", m), ("intact", ~m)):
                ee, ss = e[use], s[use]
                if ee.size == 0:
                    continue
                for label, kk in (("raw", float(ndtri(0.975))), ("calibrated", k95[variant])):
                    flag = kk * ss > tol
                    big = ee > tol
                    rows.append(dict(variant=variant, set=kind, region=region, tolerance=tol, interval=label,
                                     frac_flagged=float(flag.mean()),
                                     error_rate_when_accepted=float(big[~flag].mean()) if (~flag).any() else np.nan,
                                     recall_of_large_errors=float(flag[big].mean()) if big.any() else np.nan,
                                     frac_large_errors=float(big.mean())))
    return rows


# ── 4: persistent tip-state change ───────────────────────────────────────────
def tip_case(kind, seed, event):
    rng = np.random.default_rng(seed)
    truth = make_cal_surface(kind, rng, 96, 128)
    obs = truth.copy()
    if event is not None:
        dsig = rng.uniform(2.0, 8.0); dz = rng.uniform(-0.10, 0.10)
        for k in range(event, obs.shape[0]):
            obs[k] = gaussian_filter1d(obs[k], 1.0 + dsig) + dz
    obs = obs + rng.normal(0, 0.02, obs.shape)
    return truth, obs.astype(np.float32)


def change_test(obs, accepted, window=12):
    """Two-window robust change statistic on O_k = std of fast-axis differences."""
    _, O, _ = rc.line_statistics(obs)
    O = np.where(accepted, O, np.nan)
    ny = O.size
    stat = np.full(ny, 0.0)
    good = O[np.isfinite(O)]
    scale = 1.4826 * np.median(np.abs(np.diff(good))) / np.sqrt(2) + 1e-12  # line-to-line scatter
    for k in range(window, ny - window):
        a, b = O[k - window:k], O[k:k + window]
        a, b = a[np.isfinite(a)], b[np.isfinite(b)]
        if a.size >= window // 2 and b.size >= window // 2:
            stat[k] = abs(np.median(b) - np.median(a)) / scale
    k_hat = int(np.argmax(stat))
    return float(stat[k_hat]), k_hat


def job_tip(args):
    kind, seed, scenario = args
    event = 48 if scenario == "tip" else None
    truth, obs = tip_case(kind, seed, event)
    damaged = np.zeros(obs.shape, bool)
    if scenario == "crash":
        rng = np.random.default_rng(seed + 9)
        damaged[44:52] = True
        obs[damaged] = rng.uniform(-0.3, 1.35, int(damaged.sum()))
    rows = []
    for v, fn in VARIANTS.items():
        r = fn(rc.single_pass(obs))
        ql = np.asarray(r.quality).mean(axis=1)
        acc = ql >= 0.5
        stat, k_hat = change_test(obs, acc)
        e = np.abs(np.asarray(r.reconstructed, float) - truth)
        s = np.asarray(r.uncertainty, float)
        post = np.zeros(obs.shape, bool); post[52:] = True
        rows.append(dict(surface=kind, seed=seed, scenario=scenario, variant=v,
                         change_stat=stat, change_line=k_hat,
                         rmse_post=float(np.sqrt(np.mean(e[post] ** 2))),
                         mean_sigma_post=float(s[post].mean()),
                         cov95_raw_post=float(np.mean(e[post] <= ndtri(0.975) * s[post])),
                         min_line_quality=float(ql[30:].min()),
                         lines_q_lt_0p5=int((ql < 0.5).sum()),
                         lines_q_lt_0p5_near_event=int((ql[44:56] < 0.5).sum())))
    return rows


def pmap(fn, jobs):
    with ProcessPoolExecutor(WORKERS) as ex:
        return list(ex.map(fn, jobs, chunksize=2))


def main():
    t = time.time()
    only = os.getenv("SPM_RELIABILITY_ONLY", "")
    bench = [(f"{s}__{c['name']}", s, c, cb.BASE_SEED + 1000 * si + ci)
             for si, s in enumerate(cb.SURFACES) for ci, c in enumerate(cb.CASES)]
    if only in ("", "gap"):
        rows = sum(pmap(job_gap, bench), [])
        pd.DataFrame(rows).to_csv(OUT / "reliability_gap_and_alteration.csv", index=False)
    print(f"gap/alteration done {time.time() - t:.0f} s", flush=True)

    k95 = {}
    for v, tag in (("published", "m07"), ("sr", "m07_sr")):
        mult = pd.read_csv(OUT / f"{tag}_calibration_multipliers.csv").set_index("nominal")
        k95[v] = float(mult.loc[0.95, "calibrated_multiplier"])
    held = [("test", si, name, b, gap) for si, name in enumerate(cal.CAL_SURFACES)
            for b in cal.SPLITS["test"] for gap in cal.CAL_GAPS]
    jobs = [(v, "heldout", it) for v in VARIANTS for it in held] + [(v, "crash_benchmark", it) for v in VARIANTS for it in bench]
    if only not in ("", "pixel"):
        jobs = []
    res = {}
    for v, kind, e, s, m in pmap(job_pixel, jobs):
        res.setdefault((v, kind), []).append((e, s, m))
    if jobs:
        pd.DataFrame(pixel_decisions(res, k95)).to_csv(OUT / "reliability_pixel_decisions.csv", index=False)
    print(f"pixel decisions done {time.time() - t:.0f} s", flush=True)

    jobs = [(k, 640_000 + s, sc) for k in ("smooth", "terraces", "rough") for s in range(6)
            for sc in ("tip", "clean", "crash")]
    if only in ("", "tip"):
        pd.DataFrame(sum(pmap(job_tip, jobs), [])).to_csv(OUT / "reliability_tip_change.csv", index=False)
    print(f"tip done {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main()
