"""Figure 6 - experimental SPM reconstruction as instrument diagnosis.

The caption asks for two to three real datasets shown as raw / reconstruction /
uncertainty, and beneath them the line-resolved innovation, adaptive noise
estimate, RTS-correction magnitude and trace-retrace agreement, with the
visible instrument events marked.

Every one of those traces was already being computed and stored - each result
``.npz`` carries ``innovation_rms``, ``r_estimate``, ``rts_correction``,
``kalman_gain`` and ``quality`` - but nothing plotted them.  This script does,
for three acquisitions chosen for distinct failure signatures:

    250315_Red3_MOBO     one sharp isolated crash (innovation peak ~99x median)
    250315_Red2_MOBO     moderate flagging, the largest RTS correction
    250315_Cali1_MOBO    pervasive low confidence on a calibration grating

The model is ``M07_S2_CT_G0_P1``, the primary single-pass method.  The
opposite pass is never supplied to the reconstruction and is used only as an
experimental consistency reference.  This avoids presenting the current P2
fusion approximation as the preferred model after the factorial benchmark
showed a large negative P1-to-P2 effect.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import figure_style as S  # noqa: E402
from make_paper_figures_3_4 import _AcquisitionUnpickler  # noqa: E402

RAW_DIR = ROOT / "SPM" / "Richard cleaned data" / "Richard raw data"
RESULT_DIR = ROOT / "SPM" / "Richard cleaned data" / "Ricahrd_kalman_results"
OUT = HERE / "figures"
OUT.mkdir(exist_ok=True)

MODEL = "M07_S2_CT_G0_P1"
DATASETS = [
    ("250315_Red3_MOBO", "Red3", "isolated crash"),
    ("250315_Red2_MOBO", "Red2", "largest smoother correction"),
    ("250315_Cali1_MOBO", "Cali1", "pervasive low confidence"),
]
FLAG_LEVEL = 0.5


def load(dataset):
    with (RAW_DIR / f"{dataset}.pickle").open("rb") as stream:
        payload = _AcquisitionUnpickler(stream).load()
    topo = np.asarray(payload["topo"].data, dtype=np.float64)
    scan_um = float(payload["topo"].header["ScanSize"]) * 1e6
    with np.load(RESULT_DIR / f"{dataset}_{MODEL}.npz", allow_pickle=False) as stored:
        result = {name: np.asarray(stored[name]) for name in stored.files}
    return topo[0], topo[1], result, scan_um


def line_rms(a):
    return np.sqrt(np.mean(np.asarray(a, float) ** 2, axis=1))


def flagged_spans(quality_line, level=FLAG_LEVEL):
    bad = quality_line < level
    spans, start = [], None
    for k, flag in enumerate(np.append(bad, False)):
        if flag and start is None:
            start = k
        elif not flag and start is not None:
            spans.append((start, k))
            start = None
    return spans


def shade(ax, spans, ymax_only=False):
    for a, b in spans:
        ax.axvspan(a, b, color=S.GAP_FILL, alpha=0.85, zorder=0, linewidth=0)


def image_panel(ax, image, scan_um, cmap, vmin, vmax, ylabel=None, scalebar=False):
    handle = ax.imshow(image, cmap=cmap, vmin=vmin, vmax=vmax,
                       extent=[0, scan_um, scan_um, 0], aspect="equal",
                       interpolation="nearest")
    ax.set_xticks([]); ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color(S.PANEL_EDGE); spine.set_linewidth(0.8)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=7.4, color=S.INK, labelpad=3)
    if scalebar:
        bar = scan_um / 5.0
        x1 = 0.93 * scan_um
        y = 0.90 * scan_um
        ax.plot([x1 - bar, x1], [y, y], color="white", linewidth=2.4,
                solid_capstyle="butt")
        ax.text(x1 - bar / 2, y - 0.035 * scan_um, f"{bar:.0f} µm", color="white",
                fontsize=6.3, ha="center", va="bottom", weight="bold")
    return handle


def trace_panel(ax, x, series, spans, ylabel, log=False, legend=False):
    shade(ax, spans)
    for values, color, label, style in series:
        ax.plot(x, values, style, color=color, linewidth=1.15, label=label)
    S.style_axis(ax)
    if log:
        ax.set_yscale("log")
    ax.set_xlim(x[0], x[-1])
    ax.set_ylabel(ylabel, fontsize=7.0, labelpad=2)
    if legend:
        ax.legend(fontsize=5.9, frameon=False, loc="upper right", ncol=2,
                  handlelength=1.3, handletextpad=0.4, columnspacing=0.9,
                  borderpad=0.15)


def build():
    S.use_paper_style()
    fig = plt.figure(figsize=(7.09, 8.75))
    gs = fig.add_gridspec(7, 3,
                          height_ratios=[1.92, 1.92, 1.92, 0.26, 0.80, 0.80, 0.94],
                          left=0.092, right=0.978, top=0.948, bottom=0.078,
                          hspace=0.22, wspace=0.10)

    for col, (dataset, short, note) in enumerate(DATASETS):
        trace, retrace, result, scan_um = load(dataset)
        recon = result["reconstructed"]
        sigma_nm = result["uncertainty"] * 1e9
        quality = result["quality"]
        q_line = quality.mean(axis=1) if quality.ndim == 2 else np.asarray(quality)
        spans = flagged_spans(q_line)
        lines = np.arange(len(q_line))

        lo, hi = np.percentile(np.concatenate([trace.ravel(), retrace.ravel()]),
                               [0.5, 99.5])
        trace_um, recon_um = trace * 1e6, recon * 1e6
        lo_um, hi_um = lo * 1e6, hi * 1e6

        ax_raw = fig.add_subplot(gs[0, col])
        image_panel(ax_raw, trace_um, scan_um, "viridis", lo_um, hi_um,
                    ylabel="raw trace" if col == 0 else None, scalebar=True)
        ax_raw.set_title(f"{short}   {note}", fontsize=7.8, color=S.INK, pad=4)

        ax_rec = fig.add_subplot(gs[1, col])
        image_panel(ax_rec, recon_um, scan_um, "viridis", lo_um, hi_um,
                    ylabel="reconstruction" if col == 0 else None)

        ax_sig = fig.add_subplot(gs[2, col])
        sig_lo = float(np.percentile(sigma_nm, 2.0))
        sig_hi = float(np.percentile(sigma_nm, 99.6))
        image_panel(ax_sig, sigma_nm, scan_um, "magma", sig_lo, sig_hi,
                    ylabel="posterior σ" if col == 0 else None)
        ax_sig.text(0.03 * scan_um, 0.075 * scan_um,
                    f"σ  {sig_lo:.2f} – {sig_hi:.2f} nm", color="white",
                    fontsize=6.2, ha="left", va="top")

        inn = np.asarray(result["innovation_rms"], float).ravel()
        r_est = np.asarray(result["r_estimate"], float).ravel()
        rts = np.asarray(result["rts_correction"], float)
        rts_line = line_rms(rts) if rts.ndim == 2 else np.abs(rts).ravel()

        ax1 = fig.add_subplot(gs[4, col])
        trace_panel(ax1, lines[:len(inn)],
                    [(inn, S.FORWARD, "innovation RMS", "-")], spans,
                    "innovation\nRMS (m)", log=True)
        twin = ax1.twinx()
        twin.plot(lines, q_line, color=S.ORANGE, linewidth=1.0, alpha=0.85)
        twin.set_ylim(-0.05, 1.08)
        twin.set_yticks([0, 1])
        twin.tick_params(axis="y", colors=S.ORANGE, labelcolor=S.ORANGE,
                         labelsize=6.2, width=0.8, length=2.4)
        twin.spines[["top", "left"]].set_visible(False)
        twin.spines["right"].set_color(S.ORANGE)
        twin.grid(False)
        if col == 2:
            twin.set_ylabel("quality q", color=S.ORANGE, fontsize=6.6, labelpad=1)
        ax1.set_xticklabels([])

        ax2 = fig.add_subplot(gs[5, col])
        trace_panel(ax2, lines[:len(r_est)],
                    [(r_est, S.PURPLE, "adaptive $\\hat{R}$", "-")], spans,
                    "adaptive\n$\\hat{R}$", log=True)
        ax2.plot(lines[:len(rts_line)], rts_line, color=S.SMOOTH, linewidth=1.0,
                 alpha=0.9, label="RTS correction RMS")
        ax2.set_xticklabels([])
        if col == 0:
            ax2.set_ylabel("$\\hat{R}$  and\n|RTS corr.|", fontsize=7.0, labelpad=2)
            ax2.legend(fontsize=5.9, frameon=False, loc="lower right", ncol=2,
                       handlelength=1.3, handletextpad=0.4, columnspacing=0.9,
                       borderpad=0.15)

        ax3 = fig.add_subplot(gs[6, col])
        disagreement = line_rms(trace - retrace) * 1e9
        to_trace = line_rms(recon - trace) * 1e9
        to_retrace = line_rms(recon - retrace) * 1e9
        trace_panel(ax3, lines,
                    [(disagreement, S.MUTED, "trace − retrace", "-"),
                     (to_trace, S.BLUE, "recon − trace", "-"),
                     (to_retrace, S.GREEN, "recon − retrace", "--")],
                    spans, "pass\ndisagreement (nm)", log=True,
                    legend=(col == 0))
        ax3.set_xlabel("scan line $k$")

        for ax in (ax1, ax2, ax3):
            if col != 0:
                ax.set_ylabel("")

    S.panel_label(fig, 0.010, 0.977, "a",
                  "Three acquisitions, primary single-pass model M07 (S2, CT, G0, P1)")
    S.panel_label(fig, 0.010, 0.352, "b", "Line-resolved estimator diagnostics")

    fig.text(0.5, 0.006,
             "Shaded bands mark lines the confidence model flagged (mean q < 0.5) — the estimator's own "
             "record of when it stopped trusting the measurement.\n"
             "The opposite pass is held out from reconstruction. Pass disagreement is a consistency check, "
             "not an accuracy check: no clean ground truth exists for these acquisitions.",
             fontsize=6.3, color=S.FOOTNOTE, ha="center", va="bottom", linespacing=1.45)

    png, pdf = S.save(fig, OUT / "figure_06_experimental_diagnostics")
    print("wrote", png.name, "and", pdf.name)


if __name__ == "__main__":
    build()
