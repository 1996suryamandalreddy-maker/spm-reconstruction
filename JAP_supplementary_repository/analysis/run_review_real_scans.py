"""Reviewer 2, comment 3: clean-scan preservation and recovery after a failure
on real AFM acquisitions, with an independent repeat-measurement reference.

Three experiments, all on the 21 AFM height acquisitions in data/afm_richard/raw
(256 x 256; heights in metres, reported here in nm):

A. Clean scans (no injected failure).  Each acquisition's trace is
   reconstructed with M07 (published settings) and with M07 using the
   reference-free settings of Sec. S16 (``run_m07_adaptive``).  We report how far
   each moves the measurement (RMS of reconstruction - raw) and, on the three
   calibration-grating scans (five passes), the change in step height, edge
   position and local contrast relative to the raw pass.

B. Injected failures with the unaltered acquisition as reference.  A band of
   w = 1, 4, 8 or 16 consecutive lines starting at line 140 of the raw trace is
   replaced by either uniform random values ("crash", same convention as the
   synthetic benchmark, spanning the normalised range -0.30..1.35) or a constant
   at the top of the range ("saturation", feedback lost).  Every method sees only
   the injected image; error is measured against the original trace, inside the
   band (recovery) and outside it (unintended change).

C. Same injections, independent reference.  For the ten paired acquisitions
   whose trace and retrace register with correlation > 0.97 (Red3 excluded,
   orientation ambiguous), the retrace - registered to the trace by subpixel
   translation - is an independent repeat measurement of the same area.  The
   error of each reconstruction against the registered retrace inside the band
   is compared with the error of the *unaltered* trace against the same
   retrace, i.e. with the floor set by genuine trace/retrace differences.

Outputs (results/review/): real_clean_scans.csv, real_grating_preservation.csv,
real_injection.csv, real_registration.csv
"""

from __future__ import annotations

import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import shift as ndi_shift

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]

import afm_calibration as ac  # noqa: E402
import review_common as rc  # noqa: E402

OUT = ROOT / "results" / "review"
OUT.mkdir(parents=True, exist_ok=True)
RAW = ROOT / "data" / "afm_richard" / "raw"
DATASETS = sorted(p.stem for p in RAW.glob("*.pickle"))
GRATINGS = ac.CALIBRATION
WIDTHS = (1, 4, 8, 16)
BAND_START = 140
KINDS = ("crash", "saturation")


# ── normalisation used for every real-data reconstruction (notebook 10) ──────
def source_normalize(image):
    image = np.asarray(image, dtype=np.float64)
    low, high = np.percentile(image, [0.5, 99.5])
    scale = float((high - low) / 1.7)
    offset = float(low + 0.3 * scale)
    return ((image - offset) / scale).astype(np.float32), offset, scale


def reconstruct(method, raw, damaged=None):
    """Return (height in metres, line quality, sigma in metres)."""
    norm, offset, scale = source_normalize(raw)
    scan = rc.single_pass(norm)
    if method == "m07":
        r = rc.run_m07(scan)
    elif method == "m07_adaptive":
        r = rc.run_m07_adaptive(scan)
    elif method == "m07_true":
        r = rc.run_m07(scan, quality=1.0 - damaged.astype(np.float32))
    else:
        raise KeyError(method)
    return (np.asarray(r.reconstructed, float) * scale + offset,
            np.asarray(r.quality, float).mean(axis=1),
            np.asarray(r.uncertainty, float) * scale)


def lines_to_mask(line_bad, shape):
    return np.repeat(np.asarray(line_bad, bool)[:, None], shape[1], axis=1)


# ── registration of the retrace onto the trace ───────────────────────────────
def register(trace, retrace):
    """Subpixel translation of the retrace that maximises correlation with the trace."""
    a = ac.plane_level(trace); b = ac.plane_level(retrace)
    fa, fb = np.fft.fft2(a - a.mean()), np.fft.fft2(b - b.mean())
    cross = fa * np.conj(fb); cross /= np.maximum(np.abs(cross), 1e-30)
    corr = np.abs(np.fft.ifft2(cross))
    iy, ix = np.unravel_index(np.argmax(corr), corr.shape)
    best = None
    for dy in np.arange(-1.0, 1.01, 0.1) + (iy if iy < a.shape[0] / 2 else iy - a.shape[0]):
        for dx in np.arange(-1.0, 1.01, 0.1) + (ix if ix < a.shape[1] / 2 else ix - a.shape[1]):
            moved = ndi_shift(np.asarray(retrace, float), (dy, dx), order=1, mode="nearest")
            core = (slice(8, -8), slice(8, -8))
            c = np.corrcoef(ac.plane_level(trace)[core].ravel(), ac.plane_level(moved)[core].ravel())[0, 1]
            if best is None or c > best[0]:
                best = (c, dy, dx, moved)
    return best


# ── grating metrology beyond step height ─────────────────────────────────────
def edge_positions(image, mid):
    """Subpixel 50 % crossings of every scan line, as a list of arrays (pixels)."""
    z = np.asarray(image, float)
    out = []
    for line in z:
        s = line - mid
        idx = np.where(np.sign(s[:-1]) != np.sign(s[1:]))[0]
        frac = s[idx] / (s[idx] - s[idx + 1])
        out.append(idx + frac)
    return out


def edge_shift(ref_edges, cand_edges, max_dist=3.0):
    shifts, lost = [], 0
    total = 0
    for r, c in zip(ref_edges, cand_edges):
        for e in r:
            total += 1
            if c.size == 0:
                lost += 1; continue
            j = int(np.argmin(np.abs(c - e)))
            if abs(c[j] - e) <= max_dist:
                shifts.append(c[j] - e)
            else:
                lost += 1
    shifts = np.asarray(shifts)
    return (float(shifts.mean()) if shifts.size else np.nan,
            float(np.sqrt(np.mean(shifts ** 2))) if shifts.size else np.nan,
            lost / max(total, 1), total)


def local_contrast(image, tile=32):
    """10-90 % height range in tiles of tile x tile pixels (tile rows are
    capped at the image height, so a narrow band is tiled along x only)."""
    z = ac.plane_level(image)
    th = min(tile, z.shape[0])
    vals = []
    for y in range(0, z.shape[0] - th + 1, th):
        for x in range(0, z.shape[1] - tile + 1, tile):
            w = z[y:y + th, x:x + tile]
            vals.append(np.percentile(w, 90) - np.percentile(w, 10))
    return np.asarray(vals)


def grating_metrics(raw, cand, scan_um, rows=None):
    """Metrology of ``cand`` relative to ``raw`` (both in metres)."""
    if rows is not None:
        raw, cand = raw[rows], cand[rows]
    lo, hi, _ = ac.two_levels(raw)
    zr, zc = ac.plane_level(raw), ac.plane_level(cand)
    # common plane removal: level the candidate with the raw image's plane so that
    # an edge shift is not produced by a different tilt fit
    plane = np.asarray(raw, float) - zr
    zc = np.asarray(cand, float) - plane
    mid = 0.5 * (lo + hi)
    px_nm = scan_um * 1000.0 / raw.shape[1]
    mean_shift, rms_shift, lost, n_edges = edge_shift(edge_positions(zr, mid), edge_positions(zc, mid))
    c_raw, c_cand = local_contrast(raw), local_contrast(cand)
    ratio = c_cand / np.maximum(c_raw, 1e-30)
    l2, h2, _ = ac.two_levels(cand)
    return {
        "step_raw_nm": (hi - lo) * 1e9, "step_nm": (h2 - l2) * 1e9,
        "step_change_nm": ((h2 - l2) - (hi - lo)) * 1e9,
        "edge_shift_mean_nm": mean_shift * px_nm, "edge_shift_rms_nm": rms_shift * px_nm,
        "edge_lost_frac": lost, "n_edges": n_edges,
        "contrast_ratio_median": float(np.median(ratio)),
        "contrast_ratio_p05": float(np.percentile(ratio, 5)),
        "contrast_ratio_p95": float(np.percentile(ratio, 95)),
        "edge_width_raw_um": ac.edge_width_um(raw, scan_um) if rows is None else np.nan,
        "edge_width_um": ac.edge_width_um(cand, scan_um) if rows is None else np.nan,
        "pixel_nm": px_nm,
    }


# ── injection ────────────────────────────────────────────────────────────────
def inject(raw, kind, width, seed):
    norm, offset, scale = source_normalize(raw)
    out = np.asarray(raw, float).copy()
    rows = slice(BAND_START, BAND_START + width)
    rng = np.random.default_rng(seed)
    if kind == "crash":
        vals = rng.uniform(-0.30, 1.35, (width, raw.shape[1]))
    elif kind == "saturation":
        vals = np.full((width, raw.shape[1]), 1.35)
    else:
        raise KeyError(kind)
    out[rows] = vals * scale + offset
    damaged = np.zeros(raw.shape, bool)
    damaged[rows] = True
    return out, damaged


def rms(a):
    return float(np.sqrt(np.mean(np.asarray(a, float) ** 2)))


def load(dataset):
    trace, retrace, scan_um = ac.load_raw(dataset)
    return np.asarray(trace, float), (None if retrace is None else np.asarray(retrace, float)), scan_um


def clean_job(dataset):
    trace, retrace, scan_um = load(dataset)
    rows, grating = [], []
    passes = [("trace", trace)] + ([("retrace", retrace)] if (retrace is not None and dataset in GRATINGS) else [])
    for pname, raw in passes:
        for method in ("m07", "m07_adaptive"):
            rec, ql, sig = reconstruct(method, raw)
            row = dict(dataset=dataset, pass_=pname, method=method, scan_um=scan_um,
                       mean_line_quality=float(ql.mean()), frac_lines_q_lt_0p5=float(np.mean(ql < 0.5)),
                       change_rms_nm=rms(rec - raw) * 1e9,
                       raw_sq_nm=float(np.std(ac.plane_level(raw)) * 1e9),
                       change_p99_nm=float(np.percentile(np.abs(rec - raw), 99) * 1e9))
            rows.append(row)
            if dataset in GRATINGS:
                grating.append(dict(dataset=dataset, pass_=pname, method=method,
                                    mean_line_quality=row["mean_line_quality"],
                                    **grating_metrics(raw, rec, scan_um)))
            if dataset in GRATINGS and method == "m07":
                # line interpolation over the lines M07 flags, applied to a clean scan
                interp = rc.line_interpolate(raw, lines_to_mask(ql < 0.5, raw.shape))
                grating.append(dict(dataset=dataset, pass_=pname, method="interp_m07mask",
                                    mean_line_quality=row["mean_line_quality"],
                                    **grating_metrics(raw, interp, scan_um)))
    return rows, grating


def injection_job(args):
    dataset, kind, width, ref = args
    trace, retrace, scan_um = load(dataset)
    seed = 7_000 + 100 * DATASETS.index(dataset) + 10 * WIDTHS.index(width) + KINDS.index(kind)
    corrupted, damaged = inject(trace, kind, width, seed)
    band = slice(BAND_START, BAND_START + width)
    rows = []
    preds = {}
    rec, ql, sig = reconstruct("m07", corrupted); preds["m07"] = rec
    preds["interp_auto"] = rc.line_interpolate(corrupted, lines_to_mask(ql < 0.5, corrupted.shape))
    det = rc.line_detection(lines_to_mask(ql < 0.5, corrupted.shape), damaged)
    rec_a, ql_a, _ = reconstruct("m07_adaptive", corrupted); preds["m07_adaptive"] = rec_a
    preds["interp_auto_adaptive"] = rc.line_interpolate(corrupted, lines_to_mask(ql_a < 0.5, corrupted.shape))
    det_a = rc.line_detection(lines_to_mask(ql_a < 0.5, corrupted.shape), damaged)
    rec_t, _, _ = reconstruct("m07_true", corrupted, damaged); preds["m07_true"] = rec_t
    preds["interp_true"] = rc.line_interpolate(corrupted, damaged)
    preds["restore_m07"] = rc.restore_intact(rec, corrupted, lines_to_mask(ql < 0.5, corrupted.shape))
    preds["injected_input"] = corrupted

    local_scale = rms(ac.plane_level(trace)[max(0, BAND_START - 16):BAND_START + width + 16]
                      - ac.plane_level(trace)[max(0, BAND_START - 16):BAND_START + width + 16].mean())
    for name, pred in preds.items():
        row = dict(dataset=dataset, kind=kind, width=width, method=name,
                   band_rmse_vs_original_nm=rms((pred - trace)[band]) * 1e9,
                   intact_change_rms_nm=rms((pred - trace)[~damaged]) * 1e9,
                   local_roughness_nm=local_scale * 1e9,
                   lines_flagged_m07=det["lines_flagged"], fp_lines_m07=det["fp"], fn_lines_m07=det["fn"],
                   lines_flagged_adaptive=det_a["lines_flagged"], fp_lines_adaptive=det_a["fp"],
                   fn_lines_adaptive=det_a["fn"])
        if ref is not None:
            ref_img, ref_corr = ref
            core = (band, slice(8, -8))
            row["band_rmse_vs_retrace_nm"] = rms((pred - ref_img)[core]) * 1e9
            row["floor_trace_vs_retrace_nm"] = rms((trace - ref_img)[core]) * 1e9
            row["registered_corr"] = ref_corr
        if dataset in GRATINGS and width >= 4:
            g = grating_metrics(trace, pred, scan_um, rows=band)
            row.update({f"band_{k}": v for k, v in g.items()
                        if k in ("step_change_nm", "edge_shift_mean_nm", "edge_shift_rms_nm", "edge_lost_frac",
                                 "contrast_ratio_median", "step_raw_nm")})
        rows.append(row)
    return rows


def main():
    started = time.time()
    workers = int(os.getenv("SPM_WORKERS", "2"))
    # registration (experiment C)
    refs, reg_rows = {}, []
    for d in DATASETS:
        trace, retrace, _ = load(d)
        if retrace is None:
            continue
        c, dy, dx, moved = register(trace, retrace)
        reg_rows.append(dict(dataset=d, registered_corr=c, shift_y=dy, shift_x=dx,
                             used_as_reference=bool(c > 0.97 and "Red3" not in d)))
        if c > 0.97 and "Red3" not in d:
            refs[d] = (moved, c)
    pd.DataFrame(reg_rows).to_csv(OUT / "real_registration.csv", index=False)
    print(pd.DataFrame(reg_rows).round(4).to_string(), flush=True)

    if (OUT / "real_grating_preservation.csv").exists() and os.getenv("SPM_RERUN_CLEAN") != "1":
        clean = None
    else:
        with ProcessPoolExecutor(workers) as ex:
            clean = list(ex.map(clean_job, DATASETS))
    if clean is None:
        pass
    else:
        pd.DataFrame(sum((c[0] for c in clean), [])).to_csv(OUT / "real_clean_scans.csv", index=False)
        pd.DataFrame(sum((c[1] for c in clean), [])).to_csv(OUT / "real_grating_preservation.csv", index=False)
    print(f"clean scans done ({time.time() - started:.0f} s)", flush=True)

    import json
    ckpt = OUT / "_real_injection_rows.jsonl"
    done = set()
    if ckpt.exists():
        for line in ckpt.read_text().splitlines():
            r = json.loads(line); done.add((r["dataset"], r["kind"], r["width"]))
    jobs = [(d, k, w, refs.get(d)) for d in DATASETS for k in KINDS for w in WIDTHS if (d, k, w) not in done]
    with ProcessPoolExecutor(workers) as ex, ckpt.open("a") as fh:
        for r in ex.map(injection_job, jobs):
            for row in r:
                fh.write(json.dumps(row) + "\n")
            fh.flush()
            print(f"  {r[0]['dataset']} {r[0]['kind']} w={r[0]['width']} ({time.time() - started:.0f} s)", flush=True)
    rows = [json.loads(line) for line in ckpt.read_text().splitlines() if line.strip()]
    pd.DataFrame(rows).to_csv(OUT / "real_injection.csv", index=False)
    print(f"done in {time.time() - started:.0f} s")


if __name__ == "__main__":
    main()
