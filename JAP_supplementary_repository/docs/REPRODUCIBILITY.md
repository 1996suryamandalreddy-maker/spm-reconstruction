# Reproducibility guide

## 1. Environment

Python 3.10 or later in a clean virtual environment; install with
`python -m pip install -e .`. The dependency list is small: NumPy, pandas,
SciPy, Matplotlib and Pillow. Optional extras: `pip install -e .[notebooks]`
for JupyterLab, `.[pptx]` for building and verifying the editable PowerPoint
deck (python-pptx, lxml). Reading the AFM pickles needs neither `aespm` nor
`torch` (see `data/README.md`).

Record the following with any recomputation:

```bash
python --version
python -m pip freeze
git rev-parse HEAD
```

## 2. Fast checks (about a minute)

```bash
python scripts/smoke_test.py               # M07 on a deterministic synthetic scan
python scripts/verify_frozen_results.py    # headline values and required frozen files
python scripts/verify_manuscript_numbers.py  # every number quoted in the two documents
python scripts/check_manifest.py           # SHA-256 of every distributed file
```

These are also what CI runs on every push.

## 3. Reproduction levels

- **Level 1 — audit, no recomputation.** Inspect `results/`, the figures and
  the plot-data CSVs; run the fast checks.
- **Level 2 — synthetic recomputation.** The true surface is known by
  construction, so RMSE, SSIM and the fast-axis relative PSD error measure reconstruction
  accuracy directly and the one-axis component contrasts are well posed. Rerun
  the figure notebooks and the synthetic analysis scripts; only the code and
  the frozen archives are needed.
- **Level 3 — experimental recomputation.** No clean pixelwise reference
  exists, so three physical constraints stand in for it: the held-out opposite
  pass (consistency, not accuracy — it is itself corrupted), the invariant
  reciprocal-space lattice peaks of a crystalline surface (a faithful linewise
  correction preserves the Bragg peaks while lowering the streak background
  between them), and the pitch and step height of a calibration grating
  (dimensional preservation). Rerun the real-data notebooks and scripts against
  the measurements in `data/`; nothing beyond this repository is needed.
  Section S14 of the Supplementary Material states the same three constraints.

## 4. Figure notebooks (recommended entry point)

`notebooks/F02`–`F07` each rebuild one figure end to end, assert agreement with
the frozen archives, draw the figure at the published size and write plot data
plus a provenance JSON to `figures/notebook_output/` (not shipped; created on
run). Runtimes range from
seconds (F02–F04) to a few minutes (F05–F07). They run from the repository root
or from `notebooks/`. `notebooks/README.md` lists what each one checks.

## 5. Analysis notebooks

In the order of their role in the paper:

1. `07_crash_ground_truth.ipynb` — controlled crash-gap cases (`results/synthetic/`);
2. `08_factorial_ablation.ipynb` — full S/C/G/P and smoother contrasts (`results/factorial_ablation/`);
3. `09_uncertainty_calibration.ipynb` — disjoint calibration/test split (`results/uncertainty_calibration/`);
4. `10_real_data_validation.ipynb` — experimental validation logic and scope (`results/real_data_validation/`).

Notebooks 07–10 are the only source of `results/synthetic/`,
`results/factorial_ablation/`, `results/uncertainty_calibration/` and
`results/real_data_validation/`; no script reproduces those four folders. The
figures are drawn separately by `figure_scripts/` and verified independently by
the `F02`–`F07` notebooks.

Outputs were stripped from these notebooks; the frozen archives they produced
are in `results/`. The full factorial archive holds 120 cases × 12 models ×
2 stages = 2880 model-stage records; seeds and run tags are in
`results/factorial_ablation/factorial_ablation_audit_full_128x128_r5.json`.

## 6. Analysis scripts

All run from the repository root and resolve `data/` automatically.

```bash
# synthetic
python analysis/run_baselines.py
python analysis/run_uncertainty_comparison.py
python analysis/run_runtime_scaling.py
python figure_scripts/supplementary/figure_S1_quality_weighting.py  # Fig. S1
python figure_scripts/supplementary/figure_S3_coverage_by_case_set.py# Fig. S3
python figure_scripts/supplementary/figure_S4_consistency_designs.py# Fig. S4
python figure_scripts/supplementary/figure_S8_coupled_twins.py      # repository-only prospective diagram

# experimental (read data/)
python analysis/run_stm_lattice.py                   # Fig. 7 metrics
python analysis/run_afm_calibration.py               # Fig. S7 metrics
python analysis/diagnose_real_consistency.py         # Fig. S4 inputs
python figure_scripts/supplementary/figure_S5_paired_pass_workflow.py# Fig. S5
python figure_scripts/supplementary/figure_S6_stm_diagnostic.py     # Fig. S6

# whole figure pipeline (Figures 4–8 and S7: vector masters, raster components, plot data)
python figure_scripts/manuscript/build_figures_04_to_08.py
python scripts/build_editable_pptx.py
python scripts/verify_editable_deck.py
```

Long-running scripts accept `SPM_BUDGET_S` (seconds) to stop early and resume.

## 7. Expected headline checks

`scripts/verify_frozen_results.py` checks, within explicit tolerances: the 2880
factorial run records; M07 as the primary single-pass confidence-weighted
model; raw and calibrated held-out 95 % coverage; a positive held-out
error–uncertainty rank correlation; the sign and magnitude of the RTS,
confidence, state, lateral and P2 RMSE effects; and the existence of the
baseline, STM, AFM and paired-consistency outputs.

## 8. Experimental data

No clean experimental ground truth exists. The repository therefore uses three
physical references: held-out opposite-pass consistency, invariant
reciprocal-space lattice peaks, and calibration-grating dimensions. See
`data/README.md` for the measurements, `DATA_AVAILABILITY.md` for permissions
and `MODEL_SCOPE.md` for the permitted claims.
