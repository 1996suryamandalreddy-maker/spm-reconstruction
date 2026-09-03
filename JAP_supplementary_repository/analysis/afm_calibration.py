"""Metrology on the AFM calibration gratings.

Three of the 21 Richard acquisitions are a certified step-height grating:

    250313_CaliSample_MOBO1   20 µm field, 256 px, trace only
    250313_CaliSample_MOBO3   20 µm field, 256 px, trace + retrace
    250315_Cali1_MOBO         20 µm field, 256 px, trace + retrace, two days later

All three measure a pitch of 5.000 µm and a step of 100-111 nm, i.e. a standard
5 µm / 100 nm calibration standard.  That is a *certified reference*, and it is
the one place in the whole real-data collection where absolute accuracy can be
checked rather than mere self-consistency.  Section 3.4 asks for exactly this
("preservation of lattice or calibration structures", "stability of downstream
metrology") and the repository only ever used these three images as pictures.

Measured here, for the raw image and every stored reconstruction:

``pitch_um``        grating period from the mean fast-axis profile
``step_height_nm``  separation of the two levels of the height histogram
``edge_width_um``   mean 10-90 % rise distance across the grating edges
``terrace_sq_nm``   roughness on the flat terraces only, away from the edges
``level_split``     how cleanly the histogram separates into two levels

Nominal pitch is exact by construction of the standard, so ``pitch_um`` doubles
as a check on the scanner's lateral calibration; ``step_height_nm`` is the
quantity a user would actually report, so a shift in it after reconstruction is
a metrology bias, not a cosmetic change.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "SPM" / "Richard cleaned data" / "Richard raw data"
RESULT_DIR = ROOT / "SPM" / "Richard cleaned data" / "Ricahrd_kalman_results"

CALIBRATION = ["250313_CaliSample_MOBO1", "250313_CaliSample_MOBO3",
               "250315_Cali1_MOBO"]
NOMINAL_PITCH_UM = 5.0
P1_MODELS = ["M01_S2_C0_G0_P1", "M07_S2_CT_G0_P1", "M09_S2_CT_GC_P1",
             "M19_S6_C0_G0_P1", "M25_S6_CT_G0_P1", "M27_S6_CT_GC_P1"]
P2_MODELS = ["M02_S2_C0_G0_P2", "M08_S2_CT_G0_P2", "M10_S2_CT_GC_P2",
             "M20_S6_C0_G0_P2", "M26_S6_CT_G0_P2", "M28_S6_CT_GC_P2"]


def load_raw(dataset):
    from make_paper_figures_3_4 import _AcquisitionUnpickler
    with (RAW_DIR / f"{dataset}.pickle").open("rb") as stream:
        payload = _AcquisitionUnpickler(stream).load()
    topo = np.asarray(payload["topo"].data, dtype=np.float64)
    scan_um = float(payload["topo"].header["ScanSize"]) * 1e6
    # Plane layout, confirmed from the arrays themselves: a 4-plane file is
    # [Height, Amplitude, Phase, ZSensor] with no retrace, so plane 1 is the
    # amplitude channel.  An 8-plane file interleaves trace and retrace for the
    # same four channels, so plane 1 *is* the retrace height.  The channel list
    # stored on the object ("Height, Amplitude, Phase, ZSensor, None x4") does
    # not describe the 8-plane layout and must not be used to index it.
    retrace = topo[1] if topo.shape[0] >= 8 else None
    return topo[0], retrace, scan_um


def available_models(dataset):
    models = []
    for model in P1_MODELS + P2_MODELS:
        if (RESULT_DIR / f"{dataset}_{model}.npz").exists():
            models.append(model)
    return models


def load_reconstruction(dataset, model):
    with np.load(RESULT_DIR / f"{dataset}_{model}.npz", allow_pickle=False) as stored:
        return np.asarray(stored["reconstructed"], dtype=np.float64)


def plane_level(image):
    z = np.asarray(image, dtype=np.float64)
    yy, xx = np.indices(z.shape)
    design = np.column_stack([xx.ravel(), yy.ravel(), np.ones(z.size)])
    coef, *_ = np.linalg.lstsq(design, z.ravel(), rcond=None)
    return z - (coef[0] * xx + coef[1] * yy + coef[2])


# ── measurements ──────────────────────────────────────────────────────────────
def pitch_um(image, scan_um):
    """Grating period from the dominant harmonic of the mean fast-axis profile."""
    profile = plane_level(image).mean(axis=0)
    profile = profile - profile.mean()
    spectrum = np.abs(np.fft.rfft(profile))
    freqs = np.fft.rfftfreq(profile.size, d=scan_um / profile.size)
    index = int(np.argmax(spectrum[2:]) + 2)
    # parabolic refinement on the log spectrum
    if 1 <= index < spectrum.size - 1:
        a, b, c = np.log(spectrum[index - 1: index + 2] + 1e-30)
        denom = a - 2 * b + c
        delta = 0.5 * (a - c) / denom if abs(denom) > 1e-12 else 0.0
    else:
        delta = 0.0
    step = freqs[1] - freqs[0]
    return float(1.0 / max(freqs[index] + delta * step, 1e-12))


def two_levels(image):
    """Two-means split of the height histogram; returns (low, high) in metres."""
    values = plane_level(image).ravel()
    lo, hi = np.percentile(values, [2, 98])
    values = values[(values >= lo) & (values <= hi)]
    centres = np.percentile(values, [25, 75]).astype(float)
    for _ in range(80):
        labels = np.argmin(np.abs(values[:, None] - centres[None, :]), axis=1)
        updated = np.array([values[labels == i].mean() if np.any(labels == i)
                            else centres[i] for i in range(2)])
        if np.allclose(updated, centres, rtol=0, atol=1e-15):
            break
        centres = updated
    labels = np.argmin(np.abs(values[:, None] - centres[None, :]), axis=1)
    spread = np.array([values[labels == i].std() if np.any(labels == i) else np.inf
                       for i in range(2)])
    separation = abs(centres[1] - centres[0]) / max(float(spread.mean()), 1e-30)
    return float(min(centres)), float(max(centres)), float(separation)


def edge_width_um(image, scan_um):
    """Mean 10-90 % rise distance across the grating edges, in micrometres.

    Measured on the mean fast-axis profile so that line noise averages out;
    a reconstruction that blurs the surface widens this.
    """
    profile = plane_level(image).mean(axis=0)
    low, high, _ = two_levels(image)
    span = high - low
    if span <= 0:
        return np.nan
    lo_level, hi_level = low + 0.1 * span, low + 0.9 * span
    px_um = scan_um / profile.size

    widths = []
    above = profile > (low + 0.5 * span)
    for i in range(1, above.size):
        if above[i] == above[i - 1]:
            continue
        window = profile[max(0, i - 12): min(profile.size, i + 13)]
        if window.size < 5:
            continue
        rising = window[-1] > window[0]
        target_a, target_b = (lo_level, hi_level) if rising else (hi_level, lo_level)
        try:
            ia = int(np.argmin(np.abs(window - target_a)))
            ib = int(np.argmin(np.abs(window - target_b)))
        except ValueError:
            continue
        if ia != ib:
            widths.append(abs(ib - ia) * px_um)
    return float(np.median(widths)) if widths else np.nan


def terrace_sq_nm(image):
    """Roughness on the flat terraces only, edges excluded."""
    z = plane_level(image)
    low, high, _ = two_levels(image)
    mid = 0.5 * (low + high)
    span = high - low
    keep = (np.abs(z - low) < 0.18 * span) | (np.abs(z - high) < 0.18 * span)
    if keep.sum() < 100:
        return np.nan
    upper = z[(z > mid) & keep]
    lower = z[(z <= mid) & keep]
    parts = [p.std() for p in (upper, lower) if p.size > 50]
    return float(np.mean(parts) * 1e9) if parts else np.nan


def measure(image, scan_um):
    low, high, separation = two_levels(image)
    return {
        "pitch_um": pitch_um(image, scan_um),
        "pitch_error_pct": (pitch_um(image, scan_um) / NOMINAL_PITCH_UM - 1.0) * 100.0,
        "step_height_nm": (high - low) * 1e9,
        "level_split": separation,
        "edge_width_um": edge_width_um(image, scan_um),
        "terrace_sq_nm": terrace_sq_nm(image),
    }
