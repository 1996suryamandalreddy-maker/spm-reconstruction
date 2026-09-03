# Reproducibility guide

## 1. Environment

Use Python 3.10 or later in a clean virtual environment. Install the snapshot with `python -m pip install -e .`. The dependency list is intentionally small: NumPy, pandas, SciPy, Matplotlib, and Pillow. JupyterLab is optional.

Record the following with any recomputation:

```bash
python --version
python -m pip freeze
git rev-parse HEAD
```

## 2. Fast checks

```bash
python scripts/smoke_test.py
python scripts/verify_frozen_results.py
python scripts/check_manifest.py
```

The first command exercises M07 on a deterministic synthetic scan. The second validates the frozen decision records and headline values used by the manuscript. The third detects missing or altered distributed files.

## 3. Synthetic analyses

The notebooks are ordered by their role in the paper:

1. `07_crash_ground_truth.ipynb` — controlled crash-gap cases;
2. `08_factorial_ablation.ipynb` — full S/C/G/P and smoother contrasts;
3. `09_uncertainty_calibration.ipynb` — disjoint calibration/test split;
4. `10_real_data_validation.ipynb` — experimental validation logic and scope;
5. `11_paper_figures.ipynb` — publication-figure assembly.

Notebook outputs were deliberately stripped from this archival snapshot to remove machine-specific paths and keep review diffs readable. Frozen outputs are supplied separately in `results/`.

The full factorial archive contains 120 cases, 12 models, and filter/smoother evaluations for 2880 model-stage records. Random seeds and run tags are stored in `results/factorial_ablation_audit_full_128x128_r5.json`.

## 4. Analysis scripts

The `analysis/` scripts can be run from the repository root. Synthetic baselines and uncertainty comparisons can be recomputed without experimental data:

```bash
python analysis/run_baselines.py
python analysis/run_uncertainty_comparison.py
python analysis/make_figure_02_corrected.py
python analysis/make_figure_04_factorial.py
python analysis/make_figure_05_baselines.py
```

Scripts that analyze STM lattice peaks, AFM calibration gratings, or paired trace/retrace acquisitions require the original data layout. They are included to expose every processing decision, but the raw inputs are not distributed.

## 5. Expected headline checks

`scripts/verify_frozen_results.py` checks, within explicit tolerances:

- 2880 full factorial run records;
- M07 as the primary single-pass confidence-weighted model;
- raw and calibrated held-out 95% coverage;
- positive held-out error–uncertainty rank correlation;
- the sign and magnitude of the RTS, confidence, state, lateral, and P2 RMSE effects;
- the existence of baseline, STM, AFM, and paired-consistency outputs.

## 6. Experimental data

No clean experimental ground truth exists. The repository therefore distinguishes three physical references: held-out opposite-pass consistency, invariant reciprocal-space lattice peaks, and calibration-grating dimensions. See `DATA_AVAILABILITY.md` for access restrictions and `MODEL_SCOPE.md` for permitted claims.

