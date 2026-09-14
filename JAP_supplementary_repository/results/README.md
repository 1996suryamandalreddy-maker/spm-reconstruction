# Frozen results

Every table the manuscript's numbers come from, one folder per experiment.
Files are frozen evidence: scripts and notebooks read them, and
`scripts/verify_manuscript_numbers.py` recomputes each quoted value from them.

| Folder / file | Produced by | Contents |
|---|---|---|
| `synthetic/` | `notebooks/07_crash_ground_truth.ipynb` | 60 controlled crash-gap cases: `case_manifest.csv` (seeds, crash rectangles, ground-truth SHA-256), `crash_metrics.csv` |
| `factorial_ablation/` | `notebooks/08_factorial_ablation.ipynb`; `analysis/factorial_effect_sizes.py` | 120 cases × 12 models × 2 stages: run archive, one-axis effects, strata CIs, run audit (seeds, tags); `factorial_effect_sizes.csv` — the paired effects drawn in Figure 4 |
| `uncertainty_calibration/` | `notebooks/09_uncertainty_calibration.ipynb` | disjoint 54/54 calibration/test split, raw and calibrated coverage, error-vs-σ, gap-transition and Red3 sanity checks |
| `baselines/` | `analysis/run_baselines.py`, `analysis/run_uncertainty_comparison.py` | TV/NLM/CS/GP against Kalman on the crash cases (blind and known-mask), tuned hyperparameters, GP-vs-Kalman uncertainty comparison (Figures 5, S3) |
| `stm_lattice/` | `analysis/run_stm_lattice.py` | reciprocal-space lattice-peak retention and artifact suppression, six STM images × eleven methods (Figure 7) |
| `afm_calibration/` | `analysis/run_afm_calibration.py` | step-height and pitch metrology on the three grating acquisitions (Figure S7) |
| `real_data_validation/` | `notebooks/10_real_data_validation.ipynb`; `analysis/diagnose_real_consistency.py` | data inventory, orientation/registration audit, held-out paired-pass metrics, trace-only diagnostics, decision summary; `real_consistency_diagnosis.csv` (Figure S4) |
| `runtime_scaling.csv` | `analysis/run_runtime_scaling.py` | wall-clock scaling of M07 with image size |

None of these tables converts an independently corrupted opposite pass into
ground truth; the permitted interpretation is set out in `docs/MODEL_SCOPE.md`.
Run `python scripts/verify_frozen_results.py` for headline and schema checks.
