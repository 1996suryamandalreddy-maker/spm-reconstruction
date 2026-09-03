from __future__ import annotations

import pickle
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"
PAPER_DIR = FIGURES / "paper"
PAPER_DIR.mkdir(parents=True, exist_ok=True)

mpl.rcParams.update(
    {
        "figure.dpi": 110,
        "savefig.dpi": 300,
        "font.size": 9,
        "axes.titlesize": 10,
        "axes.labelsize": 9,
        "legend.fontsize": 8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    }
)

COLORS = {"automatic": "#3465a4", "oracle_mask": "#cc0000"}


def _discard_torch_storage(_: bytes) -> None:
    """Avoid a heavyweight torch dependency for an unused tensor in the pickle."""
    return None


def _placeholder_tensor(_storage, _offset, size, _stride, *_) -> np.ndarray:
    return np.empty(tuple(size), dtype=np.float64)


class _IBWDataPlaceholder:
    """Minimal state carrier for the unavailable aespm.tools.IBWData class."""

    def __setstate__(self, state) -> None:
        if isinstance(state, dict):
            self.__dict__.update(state)
        else:
            self.__dict__["state"] = state


class _AcquisitionUnpickler(pickle.Unpickler):
    def find_class(self, module: str, name: str):
        if (module, name) == ("torch.storage", "_load_from_bytes"):
            return _discard_torch_storage
        if (module, name) == ("torch._utils", "_rebuild_tensor_v2"):
            return _placeholder_tensor
        if (module, name) == ("aespm.tools", "IBWData"):
            return _IBWDataPlaceholder
        return super().find_class(module, name)


def save_figure(fig: plt.Figure, stem: str) -> None:
    for suffix in ("png", "pdf"):
        fig.savefig(PAPER_DIR / f"{stem}.{suffix}", bbox_inches="tight", facecolor="white")


def make_figure_3() -> None:
    metrics_path = RESULTS / "synthetic" / "crash_metrics.csv"
    montage_path = FIGURES / "synthetic" / "crash_examples.png"
    if not metrics_path.exists() or not montage_path.exists():
        raise FileNotFoundError("Frozen synthetic validation artifacts are missing")

    crash = pd.read_csv(metrics_path)
    required = {
        "case",
        "method",
        "gap_width_lines",
        "rmse_corrupted",
        "corrupt_rmse_improvement_pct",
        "coverage95_corrupted",
    }
    missing = required - set(crash.columns)
    if missing:
        raise ValueError(f"Synthetic metrics are missing columns: {sorted(missing)}")

    gap = crash.loc[
        crash["case"].astype(str).str.fullmatch(r"(?:one_failed_line|gap_\d+)")
    ].copy()
    gap["gap_width_lines"] = pd.to_numeric(gap["gap_width_lines"], errors="coerce")
    gap = gap.dropna(subset=["gap_width_lines"])
    curves = (
        gap.groupby(["method", "gap_width_lines"], observed=True)
        .agg(
            improvement=("corrupt_rmse_improvement_pct", "mean"),
            coverage=("coverage95_corrupted", "mean"),
        )
        .reset_index()
    )

    fig = plt.figure(figsize=(12, 7), constrained_layout=True)
    grid = fig.add_gridspec(2, 2, width_ratios=[1.55, 1])
    ax0 = fig.add_subplot(grid[:, 0])
    ax0.imshow(plt.imread(montage_path))
    ax0.set_axis_off()
    ax0.set_title("a  Representative corrupted scans and reconstructions", loc="left")

    ax1 = fig.add_subplot(grid[0, 1])
    ax2 = fig.add_subplot(grid[1, 1])
    labels = {"automatic": "Automatic detection", "oracle_mask": "Known failed-line mask"}
    for method, group in curves.groupby("method", observed=True):
        group = group.sort_values("gap_width_lines")
        color = COLORS.get(method)
        label = labels.get(method, method.replace("_", " ").title())
        ax1.plot(group.gap_width_lines, group.improvement, "o-", label=label, color=color)
        ax2.plot(group.gap_width_lines, group.coverage, "o-", label=label, color=color)

    ax1.axhline(0, color="0.4", lw=0.8)
    ax2.axhline(0.95, color="0.4", ls="--", lw=0.8, label="Nominal 95%")
    ax1.set(
        title="b  Recovery within the corrupted region",
        xlabel="Failed-line gap width (lines)",
        ylabel="RMSE improvement (%)",
        xscale="log",
    )
    ax2.set(
        title="c  Uncertainty coverage within the corrupted region",
        xlabel="Failed-line gap width (lines)",
        ylabel="Observed 95% interval coverage",
        xscale="log",
        ylim=(0, 1.03),
    )
    for ax in (ax1, ax2):
        ax.grid(alpha=0.2)
        ax.legend(frameon=False)

    fig.suptitle("Known-ground-truth reconstruction analysis", fontsize=12)
    save_figure(fig, "figure_03_ground_truth_analysis")
    plt.close(fig)


def make_figure_4() -> None:
    richard = ROOT / "SPM" / "Richard cleaned data"
    raw_path = richard / "Richard raw data" / "250315_Red3_MOBO.pickle"
    result_path = (
        richard
        / "Ricahrd_kalman_results"
        / "250315_Red3_MOBO_M28_S6_CT_GC_P2.npz"
    )
    if not raw_path.exists() or not result_path.exists():
        raise FileNotFoundError("Frozen Red3 experimental artifacts are missing")

    # This is a trusted, repository-local acquisition artifact. Its topography
    # is NumPy-backed; an unrelated measured-signal field is torch-backed. The
    # custom unpickler replaces only that unused tensor with a placeholder.
    with raw_path.open("rb") as stream:
        payload = _AcquisitionUnpickler(stream).load()
    topo = np.asarray(payload["topo"].data, dtype=np.float64)
    if topo.ndim != 3 or topo.shape[0] < 2 or not np.isfinite(topo[:2]).all():
        raise ValueError(f"Unexpected Red3 topography shape: {topo.shape}")
    trace_nm, retrace_nm = topo[0] * 1e9, topo[1] * 1e9

    with np.load(result_path, allow_pickle=False) as stored:
        result = {key: np.asarray(stored[key]) for key in stored.files}
    required = {"reconstructed", "uncertainty", "quality"}
    missing = required - set(result)
    if missing:
        raise ValueError(f"Frozen reconstruction is missing arrays: {sorted(missing)}")

    reconstruction_nm = result["reconstructed"] * 1e9
    uncertainty_nm = result["uncertainty"] * 1e9
    lo, hi = np.percentile(np.concatenate([trace_nm.ravel(), retrace_nm.ravel()]), [0.5, 99.5])
    difference = reconstruction_nm - trace_nm
    dlim = np.percentile(np.abs(difference), 99)

    fig, axes = plt.subplots(2, 3, figsize=(11.2, 6.8), constrained_layout=True)
    panels = [
        (trace_nm, "a  Acquired trace", "gray", lo, hi, "Height (nm)"),
        (retrace_nm, "b  Acquired retrace", "gray", lo, hi, "Height (nm)"),
        (reconstruction_nm, "c  Reconstructed surface", "gray", lo, hi, "Height (nm)"),
        (difference, "d  Reconstruction - trace", "coolwarm", -dlim, dlim, "Change (nm)"),
        (result["quality"], "e  Measurement quality", "viridis", 0, 1, "Quality"),
        (
            uncertainty_nm,
            "f  Posterior uncertainty",
            "magma",
            0,
            np.percentile(uncertainty_nm, 99),
            "Sigma (nm)",
        ),
    ]
    for ax, (image, title, cmap, vmin, vmax, label) in zip(axes.flat, panels):
        view = ax.imshow(image, cmap=cmap, vmin=vmin, vmax=vmax, aspect="equal")
        ax.set_title(title, loc="left")
        ax.set_axis_off()
        fig.colorbar(view, ax=ax, label=label, fraction=0.046, pad=0.02)

    fig.suptitle("Real-data paired-pass reconstruction and uncertainty", fontsize=12)
    save_figure(fig, "figure_04_real_data")
    plt.close(fig)


if __name__ == "__main__":
    make_figure_3()
    make_figure_4()
    print("Generated Figures 3 and 4 in figures/paper (PNG and PDF).")
