# Analysis scripts (computation only)

Everything here computes; nothing here draws. Each `run_*` script produces one
frozen table in `../results/`, and the figure scripts in `../figure_scripts/`
read those tables. Run from the repository root; every path, including the
experimental data in `../data/`, is resolved automatically.

| Script | Produces | Reads |
|---|---|---|
| `run_baselines.py` | `results/baselines/baseline_comparison.csv`, `baseline_hyperparameters.json` | synthetic crash cases (`case_bench.py`) |
| `run_uncertainty_comparison.py` | `results/baselines/uncertainty_comparison.csv` | synthetic crash cases |
| `run_runtime_scaling.py` | `results/runtime_scaling.csv` | synthetic scans |
| `run_stm_lattice.py` | `results/stm_lattice/stm_lattice_metrics.csv` | `data/stm_corrupt/` |
| `run_afm_calibration.py` | `results/afm_calibration/afm_calibration_metrology.csv` | `data/afm_richard/` |
| `diagnose_real_consistency.py` | `results/real_data_validation/real_consistency_diagnosis.csv` | `data/afm_richard/`, real-data audit tables |
| `factorial_effect_sizes.py` | `results/factorial_ablation/factorial_effect_sizes.csv` (drawn in Figure 4) | factorial run archive |

Libraries imported by the scripts, the figure scripts and the notebooks:

| Module | Role |
|---|---|
| `case_bench.py` | regenerates the notebook-07 synthetic crash benchmark exactly (checked against `results/synthetic/case_manifest.csv`) |
| `stm_lattice.py` | reciprocal-space lattice-peak metrics and loaders for the STM images |
| `afm_calibration.py` | step-height / pitch metrology on the calibration gratings and loaders for the AFM pickles |
| `afm_pickle.py` | reads the collaborator pickles without `torch` or `aespm` |
| `baselines/` | TV, NLM, CS and GP reference methods |
| `_compat.py` | SciPy fallbacks so the scripts run on a minimal environment |

Long runs accept `SPM_BUDGET_S` (seconds) to stop early and resume; their
JSONL checkpoints and logs are excluded from the snapshot, the final tables are
covered by `MANIFEST.sha256`.
