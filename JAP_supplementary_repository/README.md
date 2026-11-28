# Physics-Informed Sequential Reconstruction of SPM Images — computational supplement

Code, data, frozen results and figures for the manuscript **"Physics-Informed
Sequential Reconstruction of Scanning Probe Microscopy Images with Uncertainty
Diagnostics"** (prepared for *Journal of Applied Physics*).

The repository contains the reconstruction implementation and all twelve model
variants, deterministic synthetic benchmarks, stored reconstructions of the
experimental AFM and STM measurements (the raw measurements are available on
request; see `docs/DATA_AVAILABILITY.md`), frozen result tables, and figure
sources. The supported numerical claims can be checked or recomputed at the
levels documented below; some submitted layouts are archived images rather than
fully regenerable artwork.

The primary model is **M07 = (S2, CT, G0, P1)**: a two-state (height, rate)
slow-axis Kalman filter with linewise observation-quality weighting
`R_eff = R / max(q, ε)`, single-pass, followed by Rauch–Tung–Striebel
smoothing. The S6 state, edge-aware lateral regularization (GC) and two-pass
fusion (P2) are retained as controlled ablations, not as uniformly better
models (`docs/MODEL_SCOPE.md`).

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
python -m pip install -e .           # numpy, pandas, scipy, matplotlib, Pillow

python scripts/smoke_test.py               # runs M07 on a synthetic crash case
python scripts/verify_frozen_results.py    # headline values and required files
python scripts/verify_manuscript_numbers.py  # every number quoted in the paper and SI
python scripts/check_manifest.py           # SHA-256 of every distributed file
```

The four checks take about a minute and are what CI runs. To regenerate a
figure, open the matching notebook in `notebooks/F02`–`F07` (each rebuilds one
figure from scratch and asserts agreement with the archives) or run the pipeline
described below.

## Where things are

| Path | What it holds |
|---|---|
| `spm_reconstruct/` | shared Kalman/RTS core (`_base.py`) and the twelve S/C/G/P model variants |
| `spm_data/` | deterministic synthetic surfaces, artifact models, scan data structures |
| `spm_eval/` | image, spectral, uncertainty and reporting metrics |
| `data/` | **experimental measurements**: 21 AFM acquisitions and 6 STM images with stored per-model reconstructions (`data/README.md`) |
| `results/` | frozen tables, one folder per experiment: synthetic crash cases, factorial ablation, uncertainty calibration, baselines, STM lattice, AFM calibration, real-data validation |
| `analysis/` | computation only: the scripts that produce every table in `results/`, the classical baselines (TV, NLM, CS, GP) and the STM/AFM metric libraries |
| `figure_scripts/` | drawing only: `manuscript/` (Figures 2–8), `supplementary/` (submitted S1–S7 plus an archived prospective diagram), shared style and the frozen Figure 2 case |
| `notebooks/` | `07`–`10` produced four of the seven `results/` archives and are their only source; `F02`–`F07` rebuild one figure each from the model code and assert it still matches the archive (`notebooks/README.md`) |
| `figures/manuscript/`, `figures/supplementary/` | archived figure assets; the prospective S8 diagram is repository-only and not in the submitted supplement |
| `figures/sources/` | what the figure scripts write: a vector PDF per figure, the individual panels, the plotted numbers and provenance records |
| `figures/editable/`, `figures/inputs/` | the two PowerPoint files; the two frozen inputs the figure scripts read |
| `docs/` | claim map, figure map, reproducibility guide, model scope, data availability, layout |
| `scripts/` | smoke test, verification utilities, deck builder, manifest tools |
| `MANIFEST.sha256` | inventory of every distributed file |

Start with [`docs/MANUSCRIPT_MAP.md`](docs/MANUSCRIPT_MAP.md) (claim → code →
evidence → figure) and [`docs/FIGURE_MAP.md`](docs/FIGURE_MAP.md) (every panel:
script, inputs, components, reproduction level).

## Reproduction levels

- **Level 1 — audit, no recomputation.** Read `results/`, the plot-data CSVs
  and the figures; run the four checks above.
- **Level 2 — synthetic recomputation.** On a synthetic scan the true surface
  is known by construction, so reconstruction error is directly measurable and
  the paired component contrasts are well posed. Rerun the figure notebooks and
  the synthetic scripts; only the code and the frozen archives are needed.
- **Level 3 — experimental recomputation.** A real acquisition has no clean
  pixelwise reference, so the experimental evidence rests on three physical
  constraints instead: the independently acquired opposite pass, which carries
  its own noise and artifacts and therefore bounds *consistency*, not accuracy;
  the reciprocal-space lattice peaks of a crystalline surface, which a linewise
  correction must leave in place while suppressing the streak background
  between them; and the pitch and step height of a calibration grating, which
  test dimensional preservation. The measurements these three tests need are in
  `data/`, so they rerun in full from this repository alone.

## Key commands

Computation (`analysis/`) and figure drawing (`figure_scripts/`) are separate:
the analysis scripts write tables to `results/` and never draw; the figure
scripts read `results/` and `data/` and only draw.

```bash
# Analyses behind the frozen tables (results/)
python analysis/run_baselines.py                 # results/baselines/
python analysis/run_uncertainty_comparison.py    # results/baselines/uncertainty_comparison.csv
python analysis/run_runtime_scaling.py           # results/runtime_scaling.csv
python analysis/run_stm_lattice.py               # results/stm_lattice/
python analysis/run_afm_calibration.py           # results/afm_calibration/
python analysis/diagnose_real_consistency.py     # results/real_data_validation/real_consistency_diagnosis.csv
python analysis/factorial_effect_sizes.py        # results/factorial_ablation/factorial_effect_sizes.csv

# Main-text figures (figure_scripts/manuscript/)
python figure_scripts/manuscript/figure_02_estimator_anatomy.py     # -> figures/sources/
python figure_scripts/manuscript/figure_03_crash_reconstructions.py # -> figures/sources/
python figure_scripts/manuscript/figure_04_paired_effects.py        # -> figures/sources/
python figure_scripts/manuscript/build_figures_04_to_08.py          # Figures 4-8 and S7 -> figures/sources/

# Supplementary figures (figure_scripts/supplementary/) -> figures/sources/
python figure_scripts/supplementary/figure_S1_quality_weighting.py
python figure_scripts/supplementary/figure_S3_coverage_by_case_set.py
python figure_scripts/supplementary/figure_S4_consistency_designs.py
python figure_scripts/supplementary/figure_S5_paired_pass_workflow.py
python figure_scripts/supplementary/figure_S6_stm_diagnostic.py
python figure_scripts/supplementary/figure_S8_coupled_twins.py  # repository-only prospective diagram
# S7 is composed by build_figures_04_to_08.py from figure_S7_calibration_panels.py

# Editable PowerPoint (needs: pip install -e .[pptx])
python scripts/build_editable_pptx.py            # figures/editable/figures_4_5_7_editable.pptx
python scripts/verify_editable_deck.py           # chart caches vs plot data

# After changing any distributed file
python scripts/rebuild_manifest.py
```

`docs/REPRODUCIBILITY.md` describes each step, expected runtimes and the
`SPM_BUDGET_S` variable for resumable long runs.

## Scientific scope

- Observation quality is linewise and enters as `R_eff = R / max(q, ε)`.
- Raw posterior standard deviation is a **relative** diagnostic; the interval
  claims in the manuscript use empirical intervals calibrated on a disjoint
  54-case set and evaluated on 54 held-out cases.
- The P2 rule is an approximate quality-weighted average, not exact
  information-form fusion, and is detrimental on average in the factorial
  benchmark.
- The lateral operation is edge-aware post-update smoothing, not a
  covariance-consistent Gaussian-process posterior.
- Opposite-pass experimental comparisons measure consistency, not accuracy
  against a clean surface; STM lattice peaks and the AFM grating are the
  physical references.

Details in [`docs/MODEL_SCOPE.md`](docs/MODEL_SCOPE.md).

## Before public release

- Confirm collaborator permission to redistribute the measurements in `data/`
  (`docs/DATA_AVAILABILITY.md`).
- Tag a release, archive it (Zenodo or equivalent) and replace the placeholders
  in the manuscript, the Supplementary Material and `CITATION.cff`:
  release/tag, archive DOI and commit SHA are **TO BE ASSIGNED**.
- Finalize the author list in `CITATION.cff`.

## License and citation

Code is released under the MIT License (`LICENSE`). Data redistribution terms
are recorded in `docs/DATA_AVAILABILITY.md`. `CITATION.cff` carries the
citation metadata, provisional until the author order and DOI are final.
