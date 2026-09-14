# Notebooks

## Why this folder exists alongside `analysis/`, `figure_scripts/` and `results/`

The three script folders cover computation, drawing and frozen output. The
notebooks cover the two things a script folder cannot:

1. **Four of the seven frozen archives in `results/` have no script equivalent.**
   `results/synthetic/`, `results/factorial_ablation/`,
   `results/uncertainty_calibration/` and `results/real_data_validation/` were
   produced by notebooks `07`–`10` and by nothing else in the repository. They
   are long, decision-heavy analyses — choosing the split, auditing the
   acquisitions, fixing the seeds — and the notebook is the record of how each
   number in those folders came to be. Deleting them would leave half the
   frozen evidence without provenance.

2. **`F02`–`F07` verify the archives instead of trusting them.** The scripts in
   `figure_scripts/` draw each figure *from* the frozen tables. The figure
   notebooks go the other way: they rebuild the underlying quantities from the
   model code, assert that the result matches the archive (ground-truth
   SHA-256, effect sizes to 1e-13, coverage to 2e-5, stored reconstructions to
   1e-9), assert the statements the manuscript makes about the figure, and only
   then draw it. That is what makes a stale archive impossible to miss, and it
   is the reason `notebooks/F02_estimator_anatomy.ipynb` is cited by name in
   the Supplementary Material as the source of main-text Figure 2.

So: `analysis/` computes, `figure_scripts/` draws, `results/` stores, and
`notebooks/` records how the stored evidence was produced and proves it is
still consistent with the code.

Every notebook is distributed output-stripped (`execution_count: null`, no
outputs) so that no machine-specific path ships and diffs stay readable. Run
them from the repository root or from `notebooks/` — the first cell finds the
root. Experimental data are read from `data/`; `SPM_EXPERIMENTAL_ROOT`
overrides that location for `F06`/`F07`. Notebook figures are written to
`figures/notebook_output/` (created on run, not shipped); the one exception is
notebook `07`, which writes the crash montage to
`figures/inputs/figure_03_crash_examples.png` because Figure 3a places it.

## Figure notebooks `F02`–`F07`

Each rebuilds one figure end to end and writes plot data plus a provenance JSON
(package versions, commit, SHA-256 of every output) to
`figures/notebook_output/`.

| Notebook | Figure | Rebuilds | Checks against | Runtime |
|---|---|---|---|---|
| `F02_estimator_anatomy.ipynb` | 2 | the frozen seed-16 crash case: `make_scan` → CT quality → forward Kalman → RTS, S2 and S6 states | `figures/inputs/figure_02_crash_case.npz` (bit-exact); physics checks on the posterior s.d. | ~10 s |
| `F03_crash_ground_truth.ipynb` | 3 | the four showcase cases of panel (a) with the notebook-07 definitions; optionally all 60 cases (`RERUN_FULL_BENCHMARK = True`, ~1.5 min) | `results/synthetic/case_manifest.csv` (ground-truth SHA-256, seeds, crash rectangles) and `crash_metrics.csv` | ~10 s |
| `F04_paired_component_effects.ipynb` | 4 | all one-axis contrasts from `MODEL_REGISTRY`, the 3 840 paired records and the 10 000-draw bootstrap | `results/factorial_ablation/factorial_ablation_effects_full_128x128_r5.csv` and `factorial_effect_sizes.csv` (to 1e-13) | ~5 s |
| `F05_external_baselines_calibration.ipynb` | 5 | the 8-line showcase with every baseline blind; **the entire held-out interval calibration** (108 M08 cases, multipliers, test coverage); optional full baseline re-run | `results/baselines/baseline_comparison.csv`, `results/synthetic/crash_metrics.csv`, `results/uncertainty_calibration/*` (case metrics to 1e-8, coverage to 2e-5) | ~3 min |
| `F06_red3_single_pass_diagnostics.ipynb` | 6 | both Red3 passes reconstructed independently with M07 from the raw pickle in `data/afm_richard/raw/` (no `torch`/`aespm` needed) | stored `*_M07_*.npz` (correlation > 0.999), `results/real_data_validation/` audit tables | ~30 s |
| `F07_stm_lattice_preservation.ipynb` | 7 | M07 recomputed from the raw Si100-Ge-3 image; all 66 lattice-metric rows (stored Kalman arrays + re-run baselines) | `data/stm_corrupt/kalman_results/*.npz` (7e-9), `results/stm_lattice/stm_lattice_metrics.csv` (exact except GP rows, which agree to a few %) | ~3 min |

The figures these notebooks draw are the pipeline's rendering, which the
published figures were laid out from; `figures/README.md` records how closely
each one matches the submitted image.

## Analysis notebooks `07`–`10`

| Notebook | Produces | Role |
|---|---|---|
| `07_crash_ground_truth.ipynb` | `results/synthetic/` — 60 controlled crash-gap cases, ground-truth hashes; the Figure 3a montage | sole source of the synthetic benchmark |
| `08_factorial_ablation.ipynb` | `results/factorial_ablation/` — 120 cases × 12 models × 2 stages; effects, strata, run audit with seeds | sole source of the factorial archive |
| `09_uncertainty_calibration.ipynb` | `results/uncertainty_calibration/` — the disjoint 54/54 calibration/test split, coverage, Red3 sanity checks | sole source of the calibration archive |
| `10_real_data_validation.ipynb` | `results/real_data_validation/` — inventory, orientation audit, paired and trace-only summaries from `data/` | sole source of the real-data archive |

An earlier pair of notebooks (`11_paper_figures`, an outdated figure assembly,
and `12_publication_revision`, a wrapper around one command) was removed in the
final revision: both duplicated work now done by `figure_scripts/`, and the
figure set 11 drew used a superseded numbering. Section S14 of the
Supplementary Material was updated accordingly.

Use the frozen CSV/JSON files to audit the submitted numbers before rerunning
one of `07`–`10`; a rerun should record the environment, commit SHA and
generated-file checksums.
