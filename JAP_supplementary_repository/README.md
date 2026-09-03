# Physics-Informed Sequential Reconstruction of SPM Images

Reviewer-facing computational supplement for the manuscript **“Physics-Informed Sequential Reconstruction of Scanning Probe Microscopy Images with Calibrated Uncertainty.”**

This repository snapshot is designed for three tasks:

1. inspect the exact reconstruction implementation and model variants;
2. audit the frozen tables and figures supporting the manuscript; and
3. rerun the synthetic analyses without access to restricted experimental files.

The primary supported reconstruction is **M07 / `(S2, CT, G0, P1)`**: a two-state, line-quality-weighted, single-pass Kalman filter followed by Rauch–Tung–Striebel smoothing. The S6 state, edge-aware lateral regularization, and current P2 fusion are retained as controlled exploratory ablations and should not be interpreted as uniformly superior models.

## Quick start

Python 3.10 or later is recommended.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -e .

python scripts/smoke_test.py
python scripts/verify_frozen_results.py
python scripts/check_manifest.py
```

The smoke test generates a small deterministic crash-corrupted surface, runs M07, and checks finite outputs, shapes, quality bounds, and uncertainty bounds. It is deliberately fast and is not a substitute for the complete benchmark.

## Repository map

| Path | Purpose |
|---|---|
| `spm_data/` | Deterministic synthetic surfaces, artifacts, and scan data structures |
| `spm_reconstruct/` | Twelve controlled S/C/G/P reconstruction variants and shared Kalman/RTS implementation |
| `spm_eval/` | Image, spectral, uncertainty, and reporting metrics |
| `analysis/` | Manuscript analysis and figure-generation scripts, classical baselines, and compact frozen outputs |
| `results/` | Frozen synthetic, factorial, uncertainty-calibration, and real-data summary tables |
| `figures/manuscript/` | Exact raster figures embedded in the revised manuscript |
| `figures/supplementary/` | Supplementary figures in PNG and vector PDF formats |
| `notebooks/` | Output-stripped analysis notebooks 07–12; notebook 12 rebuilds the revised figures |
| `docs/` | Claim map, reproducibility guide, model scope, data policy, and layout documentation |
| `scripts/` | Fast verification utilities used locally and in CI |
| `MANIFEST.sha256` | SHA-256 inventory of the distributed snapshot |

See [`docs/MANUSCRIPT_MAP.md`](docs/MANUSCRIPT_MAP.md) for the direct mapping from manuscript claims to code, result tables, and figures.

## Reproduction levels

- **Level 1 — audit, no recomputation:** inspect `results/`, `analysis/results/`, and the supplied figures; run `verify_frozen_results.py` and `check_manifest.py`.
- **Level 2 — synthetic recomputation:** run the deterministic notebooks and factorial/baseline scripts. This requires only the distributed repository and Python dependencies.
- **Level 3 — experimental recomputation:** requires the original SPM pickle/IBW files and processed per-model arrays. Those files are not redistributed here; see [`docs/DATA_AVAILABILITY.md`](docs/DATA_AVAILABILITY.md).

## Key commands

From the repository root:

```bash
# Fast implementation check
python scripts/smoke_test.py

# Validate headline values and required frozen files
python scripts/verify_frozen_results.py

# Verify file integrity after download
python scripts/check_manifest.py

# Regenerate synthetic/frozen-result figures
python analysis/make_figure_02_corrected.py
python analysis/make_figure_04_factorial.py
python analysis/make_figure_05_baselines.py
python analysis/make_figure_s1_consistency.py
python analysis/publication_figures.py
```

`analysis/publication_figures.py` writes assembled figures, individual PNG/SVG/PDF panels, plot-data CSV files, and an assembly map under `figures/publication/`. Use `--experimental-root PATH` only on a machine authorized to read the original experimental measurements. `scripts/build_editable_figures.mjs` assembles the supplied panels as movable PowerPoint objects with editable panel labels; every quantitative panel remains reproducible from Python and includes its plot data.

Experimental figure scripts are included for transparency but require the restricted raw/processed data described in the data-availability document.

## Scientific interpretation

- Observation quality is linewise in the reported implementation and enters as `R_eff = R / max(q, epsilon)`.
- Raw posterior standard deviation is a **relative diagnostic**. Manuscript interval claims use a disjoint empirical calibration set.
- The current P2 rule is an approximate quality-weighted average, not exact information-form fusion, and performs poorly on average in the factorial benchmark.
- The optional lateral operation is edge-aware post-update smoothing, not a covariance-consistent Gaussian-process posterior.
- Opposite-pass experimental comparisons measure consistency, not clean-ground-truth accuracy.

These boundaries are summarized in [`docs/MODEL_SCOPE.md`](docs/MODEL_SCOPE.md).

## Versioning and archival release

Before journal submission, create an immutable release, archive it with Zenodo or an equivalent repository, and replace the placeholders below in the manuscript and Supplementary Material:

- GitHub release/tag: **TO BE ASSIGNED**
- Archive DOI: **TO BE ASSIGNED**
- Exact commit SHA: **TO BE ASSIGNED**

## License and citation

Code is distributed under the MIT License in [`LICENSE`](LICENSE). Data may have different access conditions; consult `docs/DATA_AVAILABILITY.md` before redistribution. Citation metadata remain provisional until the manuscript author order and DOI are finalized.
