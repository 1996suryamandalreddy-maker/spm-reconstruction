"""Reviewer 2, comment 4: sensitivity to normalisation, detector thresholds,
filter parameters, noise level (scan speed) and sampling (scan size / line
spacing), for M07 with published settings and with the self-referenced (SR)
settings of Sec. S16.

Case panel (49 single-pass cases, ground truth known):
  * 25 crash-benchmark cases (case_bench, 96 x 128): one_failed_line, gap_4,
    gap_16, partial_line and clean, for the five surface families;
  * 24 factorial-simulator cases (spm_data.make_scan, 96 x 128, sigma 0.025):
    drift, tip_change, oscillation and 4-line crash for sinusoidal,
    step_terrace and rough surfaces, two seeds each (seeds 610000+).

Experiments (results/review/sensitivity_*.csv)
  normalisation  affine re-scalings of the same input; output mapped back
  thresholds     theta_c, theta_o, tau_cons, theta_t one at a time x0.5..x2
  filter         sigma_s, sigma_sk, sigma_meas x0.25..x4; alpha_R 0.9/0.99/1.0
  noise          measurement noise 0.01..0.08 (crash-4 and clean, 3 surfaces x 3 seeds)
  sampling       one 384 x 512 surface observed over 1x, 2x and 4x larger fields
                 on the same 96 x 128 grid (pixel and line spacing x1, x2, x4)
"""

from __future__ import annotations

import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter, zoom

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]

import case_bench as cb  # noqa: E402
import review_common as rc  # noqa: E402
from spm_data import make_scan  # noqa: E402
from spm_data.surfaces import rough, step_terrace  # noqa: E402

OUT = ROOT / "results" / "review"
OUT.mkdir(parents=True, exist_ok=True)
WORKERS = int(os.getenv("SPM_WORKERS", "2"))


# ── case panel ───────────────────────────────────────────────────────────────
def panel():
    cases = []
    names = {"one_failed_line", "gap_4", "gap_16", "partial_line", "clean"}
    for si, s in enumerate(cb.SURFACES):
        for ci, c in enumerate(cb.CASES):
            if c["name"] in names:
                d, tm, rm, _ = cb.make_case(s, c, cb.BASE_SEED + 1000 * si + ci)
                cases.append(dict(source="crash_benchmark", surface=s, artifact=c["name"],
                                  obs=np.asarray(d.forward, np.float32),
                                  truth=np.asarray(d.true_surface, np.float32),
                                  damaged=np.asarray(tm) > 0, sigma_noise=cb.SIGMA_MEAS))
    seed = 610_000
    for s in ("sinusoidal", "step_terrace", "rough"):
        for art, kw in (("drift", {}), ("tip_change", {}), ("oscillation", {}),
                        ("crash", dict(min_width=4, max_width=4, partial_prob=0.0))):
            for _ in range(2):
                d = make_scan(seed=seed, Ny=96, Nx=128, surface_type=s, artifacts=[art], **kw)
                seed += 1
                cases.append(dict(source="factorial_sim", surface=s, artifact=art,
                                  obs=np.asarray(d.forward, np.float32),
                                  truth=np.asarray(d.true_surface, np.float32),
                                  damaged=np.asarray(d.artifact_mask) > 0.5, sigma_noise=0.025))
    return cases


CASES = None


def get_cases():
    global CASES
    if CASES is None:
        CASES = panel()
    return CASES


def evaluate(case, pred, quality):
    sc = rc.score(pred, case["truth"], case["obs"], case["damaged"], case["sigma_noise"])
    det = rc.line_detection(rc.detected_line_mask(quality), case["damaged"])
    return {**sc, "fp_lines": det["fp"], "fn_lines": det["fn"],
            "mean_q_undamaged_lines": float(np.asarray(quality).mean(axis=1)[~case["damaged"].any(axis=1)].mean())}


def run(variant, obs, params=None):
    scan = rc.single_pass(obs)
    if variant == "published":
        return rc.run_m07(scan, params=params)
    return rc.run_m07_adaptive(scan, params=params)


# ── experiments ──────────────────────────────────────────────────────────────
NORMALISATIONS = {
    # name: (gain, offset) applied to the benchmark's own [0, 1] normalisation
    "reference_0to1": (1.0, 0.0),
    "real_data_convention": (1.7 / 1.0, -0.3),     # notebook-10 mapping of the 0.5/99.5 % range to [-0.3, 1.4]
    "half_range": (0.5, 0.25),                      # feature occupies half of the normalised range
    "quarter_range": (0.25, 0.375),
    "double_range_clipped": (2.0, -0.5),            # range exceeds the state clip [-0.3, 1.4]
    "physical_metres_100nm": (1e-7, 0.0),           # un-normalised input in metres
}


def job_norm(args):
    idx, name, variant = args
    c = get_cases()[idx]
    g, o = NORMALISATIONS[name]
    r = run(variant, c["obs"] * g + o)
    pred = (np.asarray(r.reconstructed, float) - o) / g
    return dict(experiment="normalisation", setting=name, variant=variant, case=idx,
                source=c["source"], surface=c["surface"], artifact=c["artifact"], **evaluate(c, pred, r.quality))


THRESH = ("theta_c", "theta_o", "tau_cons", "theta_t")
FILTER = ("sigma_s", "sigma_sk", "sigma_meas")


def job_param(args):
    idx, experiment, key, factor, variant = args
    c = get_cases()[idx]
    base = rc.m07_params()
    if key == "alpha_R":
        params = {"alpha_R": factor}
    else:
        params = {key: base[key] * factor}
    if variant == "sr" and key in ("sigma_s", "sigma_sk"):
        params = {}  # SR sets sigma_s from the data; scaled separately below
        r = rc.run_m07_adaptive(rc.single_pass(c["obs"]), q_factor=factor)
    elif variant == "sr" and key in THRESH:
        # SR has no absolute thresholds; scale its single setting z0 instead (theta_t is shared)
        if key == "theta_t":
            r = rc.run_m07_adaptive(rc.single_pass(c["obs"]), params=params)
        else:
            return None
    else:
        r = run(variant, c["obs"], params)
    return dict(experiment=experiment, setting=key, factor=factor, variant=variant, case=idx,
                source=c["source"], surface=c["surface"], artifact=c["artifact"],
                **evaluate(c, r.reconstructed, r.quality))


def job_z0(args):
    idx, z0 = args
    c = get_cases()[idx]
    scan = rc.single_pass(c["obs"])
    q0 = rc.build_quality_robust(scan.forward, z0=z0)
    s = max(rc.estimate_process_scale(scan.forward, q0), 1e-3)
    r = rc.run_m07_robust(scan, params=dict(sigma_s=s, sigma_sk=0.5 * s), robust=dict(z0=z0))
    return dict(experiment="thresholds", setting="z0", factor=z0 / rc.ROBUST_DEFAULTS["z0"], variant="sr",
                case=idx, source=c["source"], surface=c["surface"], artifact=c["artifact"],
                **evaluate(c, r.reconstructed, r.quality))


def make_cal_surface(kind, rng, ny, nx):
    if kind == "smooth":
        f = gaussian_filter(rng.normal(size=(ny, nx)), sigma=(ny / 12, nx / 12))
        return (f - f.min()) / (np.ptp(f) + 1e-12)
    if kind == "terraces":
        return step_terrace(ny, nx, rng, n_steps=14).astype(float)
    if kind == "rough":
        return rough(ny, nx, rng, beta=2.2).astype(float)
    raise KeyError(kind)


def job_noise(args):
    kind, seed, noise, gap, variant = args
    rng = np.random.default_rng(seed)
    truth = make_cal_surface(kind, rng, 96, 128)
    obs = truth + rng.normal(0, noise, truth.shape)
    damaged = np.zeros(truth.shape, bool)
    if gap:
        damaged[46:46 + gap] = True
        obs[damaged] = rng.uniform(-0.3, 1.35, int(damaged.sum()))
    c = dict(obs=obs.astype(np.float32), truth=truth, damaged=damaged, sigma_noise=noise)
    r = run(variant, c["obs"])
    return dict(experiment="noise", setting=f"noise_{noise}", noise=noise, gap=gap, variant=variant,
                surface=kind, seed=seed, **evaluate(c, r.reconstructed, r.quality))


def job_sampling(args):
    kind, seed, fov, gap, variant = args
    rng = np.random.default_rng(seed)
    big = make_cal_surface(kind, rng, 384, 512)
    # field of view fov x (96 x 128 base field) sampled on the same 96 x 128 grid
    ny, nx = 96 * fov, 128 * fov
    y0, x0 = (384 - ny) // 2, (512 - nx) // 2
    crop = big[y0:y0 + ny, x0:x0 + nx]
    truth = zoom(crop, 1.0 / fov, order=1) if fov > 1 else crop
    truth = (truth - truth.min()) / (np.ptp(truth) + 1e-12)
    rng2 = np.random.default_rng(seed + 5)
    obs = truth + rng2.normal(0, 0.02, truth.shape)
    damaged = np.zeros(truth.shape, bool)
    if gap:
        damaged[46:46 + gap] = True
        obs[damaged] = rng2.uniform(-0.3, 1.35, int(damaged.sum()))
    c = dict(obs=obs.astype(np.float32), truth=truth, damaged=damaged, sigma_noise=0.02)
    r = run(variant, c["obs"])
    return dict(experiment="sampling", setting=f"fov_x{fov}", fov=fov, gap=gap, variant=variant,
                surface=kind, seed=seed,
                line_increment_rms=float(np.sqrt(np.mean(np.diff(truth, axis=0) ** 2))),
                sigma_s_used=getattr(r, "params", {}).get("sigma_s", rc.m07_params()["sigma_s"]),
                **evaluate(c, r.reconstructed, r.quality))


def pmap(fn, jobs):
    with ProcessPoolExecutor(WORKERS) as ex:
        return [r for r in ex.map(fn, jobs, chunksize=4) if r is not None]


def main():
    t = time.time()
    n = len(get_cases())
    rows = pmap(job_norm, [(i, k, v) for i in range(n) for k in NORMALISATIONS for v in ("published", "sr")])
    pd.DataFrame(rows).to_csv(OUT / "sensitivity_normalisation.csv", index=False)
    print(f"normalisation done {time.time() - t:.0f} s", flush=True)

    jobs = [(i, "thresholds", k, f, v) for i in range(n) for k in THRESH for f in (0.5, 0.75, 1.0, 1.5, 2.0)
            for v in ("published", "sr")]
    rows = pmap(job_param, jobs)
    rows += pmap(job_z0, [(i, z) for i in range(n) for z in (3.0, 4.5, 9.0, 12.0)])
    pd.DataFrame(rows).to_csv(OUT / "sensitivity_thresholds.csv", index=False)
    print(f"thresholds done {time.time() - t:.0f} s", flush=True)

    jobs = [(i, "filter", k, f, v) for i in range(n) for k in FILTER for f in (0.25, 0.5, 1.0, 2.0, 4.0)
            for v in ("published", "sr")]
    jobs += [(i, "filter", "alpha_R", a, v) for i in range(n) for a in (0.90, 0.99, 1.0) for v in ("published", "sr")]
    rows = pmap(job_param, jobs)
    pd.DataFrame(rows).to_csv(OUT / "sensitivity_filter.csv", index=False)
    print(f"filter done {time.time() - t:.0f} s", flush=True)

    jobs = [(k, 620_000 + s, nz, g, v) for k in ("smooth", "terraces", "rough") for s in range(3)
            for nz in (0.01, 0.02, 0.04, 0.08) for g in (0, 4) for v in ("published", "sr")]
    pd.DataFrame(pmap(job_noise, jobs)).to_csv(OUT / "sensitivity_noise.csv", index=False)
    print(f"noise done {time.time() - t:.0f} s", flush=True)

    jobs = [(k, 630_000 + s, f, g, v) for k in ("smooth", "terraces", "rough") for s in range(3)
            for f in (1, 2, 4) for g in (0, 4) for v in ("published", "sr")]
    pd.DataFrame(pmap(job_sampling, jobs)).to_csv(OUT / "sensitivity_sampling.csv", index=False)
    print(f"sampling done {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main()
