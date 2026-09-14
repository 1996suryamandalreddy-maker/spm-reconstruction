"""Lattice-fidelity metrics for the real STM images.

``data/stm_corrupt/kalman_results/REPORT.md`` says of the six corruptSTM acquisitions:

    "No clean ground truth or paired retrace is available, so RMSE, SSIM, and
    reconstruction accuracy cannot be measured."

True for pixel fidelity - but these are atomic-resolution images of crystalline
surfaces, and a periodic lattice is an independent reference.  Section 3.4 asks
for exactly this ("preservation of lattice or calibration structures") and
nothing in the repository measured it.

The idea: locate the dominant Bragg peaks in the *raw* image's 2-D power
spectrum, then follow those same peaks through every reconstruction.  A
correction that genuinely removes measurement artifacts leaves the lattice
peaks where they are, keeps their amplitude, and lowers the background between
them - so lattice contrast rises.  A correction that merely blurs lowers the
peaks with everything else.  The two are indistinguishable in real space and
easy to tell apart here.

Metrics per image and method
----------------------------
``peak_retention``   mean reconstructed / raw amplitude at the raw peaks (1 = kept)
``peak_shift_nm_inv`` mean displacement of those peaks (0 = lattice not moved)
``lattice_contrast`` mean peak amplitude over the local spectral background
``contrast_gain``    reconstructed / raw lattice contrast (> 1 = clearer lattice)
``streak_power``     absolute spectral power on the k_x = 0 axis, which is where
                     a horizontal line artifact puts its energy
``background_suppression`` raw / reconstructed spectral background between the
                     peaks; read it *together with* ``peak_retention``, because a
                     method that simply blurs also drives the background down
``hf_noise``         mean amplitude above 0.7 of Nyquist, away from the peaks
``row_jump_p95``     the real-space proxy from REPORT.md, for continuity

Scan sizes come from ``data/stm_corrupt/raw/readme_corruptSTM.txt``.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
IMAGE_DIR = ROOT / "data" / "stm_corrupt" / "raw"
RESULT_DIR = ROOT / "data" / "stm_corrupt" / "kalman_results"

# Field of view in nm, from readme_corruptSTM.txt.
SCAN_NM = {
    "AuSi111-1": 20.0, "AuSi111-3": 9.0, "Si100-Ge-1": 30.0,
    "Si100-Ge-2": 20.0, "Si100-Ge-3": 12.0, "Si111-1": 7.5,
}
SURFACE = {
    "AuSi111-1": "Si(111)-5×2-Au", "AuSi111-3": "Si(111)-5×2-Au",
    "Si100-Ge-1": "Si(100)-2×1-Ge", "Si100-Ge-2": "Si(100)-2×1-Ge",
    "Si100-Ge-3": "Si(100)-2×1-Ge", "Si111-1": "Si(111)",
}
BIAS_V = {"AuSi111-1": -1.9, "AuSi111-3": -1.6, "Si100-Ge-1": 1.5,
          "Si100-Ge-2": -1.75, "Si100-Ge-3": -1.9, "Si111-1": 0.75}

KALMAN_MODELS = ["M01_S2_C0_G0_P1", "M07_S2_CT_G0_P1", "M09_S2_CT_GC_P1",
                 "M19_S6_C0_G0_P1", "M25_S6_CT_G0_P1", "M27_S6_CT_GC_P1"]

N_PEAKS = 4
PEAK_RADIUS_PX = 3          # search / sampling disc around a reference peak
AXIS_GUARD_PX = 2           # columns around k_x = 0 excluded from peak hunting
K_MIN_FRACTION = 0.08       # ignore the very-low-k envelope (steps, tilt)
K_MAX_FRACTION = 0.60       # ignore the near-Nyquist band (pixel-scale noise)
HF_FRACTION = 0.70          # "high frequency" starts here, as a fraction of Nyquist


# ── spectra ───────────────────────────────────────────────────────────────────
def spectrum(image, scan_nm):
    """Windowed FFT magnitude with the reciprocal-space axes in nm^-1."""
    a = np.asarray(image, dtype=float)
    a = a - a.mean()
    ny, nx = a.shape
    window = np.outer(np.hanning(ny), np.hanning(nx))
    mag = np.abs(np.fft.fftshift(np.fft.fft2(a * window)))
    ky = np.fft.fftshift(np.fft.fftfreq(ny, d=scan_nm / ny))
    kx = np.fft.fftshift(np.fft.fftfreq(nx, d=scan_nm / nx))
    return mag, kx, ky


def _grids(kx, ky):
    KX, KY = np.meshgrid(kx, ky)
    return KX, KY, np.hypot(KX, KY)


def find_reference_peaks(image, scan_nm, n_peaks=N_PEAKS):
    """Dominant lattice peaks of the raw image, as (row, col) indices.

    The k_x = 0 column is excluded: that is where a horizontal line artifact
    concentrates its energy, and it is not a lattice reflection.
    """
    mag, kx, ky = spectrum(image, scan_nm)
    ny, nx = mag.shape
    _KX, _KY, K = _grids(kx, ky)
    k_nyq = min(abs(kx).max(), abs(ky).max())

    searchable = (K > K_MIN_FRACTION * k_nyq) & (K < K_MAX_FRACTION * k_nyq)
    cx = nx // 2
    searchable[:, cx - AXIS_GUARD_PX: cx + AXIS_GUARD_PX + 1] = False

    working = np.where(searchable, mag, 0.0)
    peaks = []
    for _ in range(n_peaks):
        idx = np.unravel_index(int(np.argmax(working)), working.shape)
        if working[idx] <= 0:
            break
        peaks.append(idx)
        for row, col in (idx, (ny - 1 - idx[0], nx - 1 - idx[1])):
            r0, r1 = max(0, row - 2 * PEAK_RADIUS_PX), min(ny, row + 2 * PEAK_RADIUS_PX + 1)
            c0, c1 = max(0, col - 2 * PEAK_RADIUS_PX), min(nx, col + 2 * PEAK_RADIUS_PX + 1)
            working[r0:r1, c0:c1] = 0.0
    return peaks


def _disc(shape, centre, radius):
    ny, nx = shape
    yy, xx = np.ogrid[:ny, :nx]
    return (yy - centre[0]) ** 2 + (xx - centre[1]) ** 2 <= radius ** 2


def peak_measurements(mag, kx, ky, peaks):
    """Amplitude and location of each reference peak in this spectrum."""
    amplitudes, positions = [], []
    for centre in peaks:
        disc = _disc(mag.shape, centre, PEAK_RADIUS_PX)
        local = np.where(disc, mag, -np.inf)
        idx = np.unravel_index(int(np.argmax(local)), mag.shape)
        amplitudes.append(float(mag[idx]))
        positions.append((float(ky[idx[0]]), float(kx[idx[1]])))
    return np.array(amplitudes), positions


def background_level(mag, kx, ky, peaks):
    """Median magnitude in the annuli that contain the peaks, peaks removed."""
    _KX, _KY, K = _grids(kx, ky)
    mask = np.zeros(mag.shape, dtype=bool)
    for centre in peaks:
        radius = float(K[centre])
        mask |= (K > 0.85 * radius) & (K < 1.15 * radius)
    for centre in peaks:
        for row, col in (centre, (mag.shape[0] - 1 - centre[0], mag.shape[1] - 1 - centre[1])):
            mask &= ~_disc(mag.shape, (row, col), 2 * PEAK_RADIUS_PX)
    return float(np.median(mag[mask])) if mask.any() else float(np.median(mag))


def streak_power(mag):
    """Absolute spectral power on the k_x = 0 axis, excluding DC.

    A line artifact offsets whole rows, which is constant along x and therefore
    lands on this axis.  Measured absolutely rather than as a share of the
    total: a method that removes power everywhere leaves the *share* unchanged
    while genuinely suppressing the streaks.
    """
    ny, nx = mag.shape
    power = mag ** 2
    axis = power[:, nx // 2].copy()
    axis[ny // 2] = 0.0
    return float(axis.sum())


def hf_level(mag, kx, ky, peaks):
    _KX, _KY, K = _grids(kx, ky)
    k_nyq = min(abs(kx).max(), abs(ky).max())
    mask = K > HF_FRACTION * k_nyq
    for centre in peaks:
        for row, col in (centre, (mag.shape[0] - 1 - centre[0], mag.shape[1] - 1 - centre[1])):
            mask &= ~_disc(mag.shape, (row, col), 2 * PEAK_RADIUS_PX)
    return float(np.mean(mag[mask])) if mask.any() else np.nan


def row_jump_p95(image):
    return float(np.percentile(np.mean(np.abs(np.diff(np.asarray(image, float), axis=0)),
                                       axis=1), 95))


# ── one comparison ────────────────────────────────────────────────────────────
def evaluate(image, raw, scan_nm, peaks, raw_stats):
    mag, kx, ky = spectrum(image, scan_nm)
    amplitudes, positions = peak_measurements(mag, kx, ky, peaks)
    background = background_level(mag, kx, ky, peaks)
    contrast = float(np.mean(amplitudes) / max(background, 1e-30))

    shifts = [float(np.hypot(p[0] - q[0], p[1] - q[1]))
              for p, q in zip(positions, raw_stats["positions"])]

    streak = streak_power(mag)
    hf = hf_level(mag, kx, ky, peaks)
    return {
        "peak_retention": float(np.mean(amplitudes / np.maximum(raw_stats["amplitudes"], 1e-30))),
        "peak_shift_nm_inv": float(np.mean(shifts)),
        "lattice_contrast": contrast,
        "contrast_gain": contrast / max(raw_stats["contrast"], 1e-30),
        "spectral_background": background,
        "background_suppression": raw_stats["background"] / max(background, 1e-30),
        "streak_power": streak,
        "streak_suppression": raw_stats["streak"] / max(streak, 1e-30),
        "hf_noise": hf,
        "hf_suppression": raw_stats["hf"] / max(hf, 1e-30),
        "row_jump_p95": row_jump_p95(image),
        "row_jump_suppression": raw_stats["row_jump"] / max(row_jump_p95(image), 1e-30),
        "correlation_with_raw": float(np.corrcoef(np.asarray(image, float).ravel(),
                                                  np.asarray(raw, float).ravel())[0, 1]),
    }


def raw_statistics(raw, scan_nm, peaks):
    mag, kx, ky = spectrum(raw, scan_nm)
    amplitudes, positions = peak_measurements(mag, kx, ky, peaks)
    background = background_level(mag, kx, ky, peaks)
    return {
        "amplitudes": amplitudes,
        "positions": positions,
        "background": background,
        "contrast": float(np.mean(amplitudes) / max(background, 1e-30)),
        "streak": streak_power(mag),
        "hf": hf_level(mag, kx, ky, peaks),
        "row_jump": row_jump_p95(raw),
        "periods_nm": [1.0 / np.hypot(*p) if np.hypot(*p) > 0 else np.inf
                       for p in positions],
    }


def load_raw(name):
    return np.load(IMAGE_DIR / f"{name}.npy")


def load_kalman(name, model):
    path = RESULT_DIR / f"{name}_{model}.npz"
    with np.load(path, allow_pickle=False) as stored:
        return np.asarray(stored["reconstructed"], dtype=float)


def estimate_noise(image):
    """Robust per-image noise scale from the along-row second difference.

    For white noise of standard deviation s, the second difference has standard
    deviation s * sqrt(6); the MAD estimator makes it robust to the streaks and
    atomic corrugation that dominate these images.
    """
    d2 = np.diff(np.asarray(image, float), n=2, axis=1)
    mad = np.median(np.abs(d2 - np.median(d2)))
    return float(1.4826 * mad / np.sqrt(6.0))
