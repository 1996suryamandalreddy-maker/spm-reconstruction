# Manuscript claim-to-artifact map

Figure and table numbers follow the submitted manuscript and Supplementary
Material; `docs/FIGURE_MAP.md` maps every figure to its script and data.

| Manuscript topic | Primary code | Frozen evidence | Figure |
|---|---|---|---|
| Sequential S2 Kalman/RTS model (Eqs. 10–20) | `spm_reconstruct/_base.py`, `spm_reconstruct/M07_S2_CT_G0_P1/model.py` | `figures/inputs/figure_02_crash_case.npz`, `results/synthetic/crash_metrics.csv` | Figs. 2, 3 |
| Implemented quality weighting `R/q` | `spm_reconstruct/_base.py`; `figure_scripts/supplementary/figure_S1_quality_weighting.py` | `results/factorial_ablation/factorial_effect_sizes.csv` | Fig. S1 |
| Paired component effects (bootstrap over paired records; case-clustered sensitivity) | `notebooks/08_factorial_ablation.ipynb`, `figure_scripts/manuscript/figure_04_paired_effects.py`, `notebooks/F04_paired_component_effects.ipynb` | `results/factorial_ablation/factorial_ablation_runs_full_128x128_r5.csv`, `results/factorial_ablation/factorial_effect_sizes.csv` | Fig. 4 |
| Model-family comparison by corruption regime | `figure_scripts/manuscript/build_figures_04_to_08.py:figure8` (radar; score normalization in the function) | `results/factorial_ablation/`, `figures/sources/plot_data/figure08_radar_scores.csv` | Fig. 8, Fig. S2 |
| External blind / known-mask baselines | `analysis/run_baselines.py`, `analysis/baselines/` | `results/baselines/baseline_comparison.csv`, `baseline_hyperparameters.json` | Fig. 5 |
| Held-out uncertainty calibration | `notebooks/F05_external_baselines_calibration.ipynb` (`09_uncertainty_calibration.ipynb` contains earlier ancillary diagnostics) | `results/uncertainty_calibration/decision_summary.json`, coverage tables | Fig. 5, Fig. S3 |
| Independent single-pass reconstruction of Red3; opposite pass as consistency reference only | `figure_scripts/manuscript/build_figures_04_to_08.py:figure6`, `notebooks/F06_red3_single_pass_diagnostics.ipynb`, `notebooks/10_real_data_validation.ipynb` | `data/afm_richard/`, `results/real_data_validation/` (orientation audit, paired metrics) | Fig. 6 |
| Bidirectional consistency designs | `analysis/diagnose_real_consistency.py` | `results/real_data_validation/real_consistency_diagnosis.csv` | Fig. S4 |
| STM lattice preservation (peak retention vs artifact suppression; raw-acquisition periods) | `analysis/stm_lattice.py`, `analysis/run_stm_lattice.py`, `notebooks/F07_stm_lattice_preservation.ipynb` | `data/stm_corrupt/`, `results/stm_lattice/stm_lattice_metrics.csv` | Fig. 7, Fig. S6 |
| AFM calibration-grating metrology | `analysis/afm_calibration.py`, `analysis/run_afm_calibration.py`, `figure_scripts/manuscript/build_figures_04_to_08.py:figureS7` | `results/afm_calibration/afm_calibration_metrology.csv` | Fig. S7 |
| Exploratory P2 diagnostics | `spm_reconstruct/M08_S2_CT_G0_P2/model.py` and the other P2 variants | factorial and real-data decision summaries | Fig. S5 |
| Runtime scaling | `analysis/run_runtime_scaling.py` | `results/runtime_scaling.csv` | text |
| Prospective coupled sample/instrument models | — (discussion) | no validation dataset | supplementary Sec. S12 |

`figures/manuscript/` and `figures/supplementary/` contain the archived figure
assets. Supplementary Figure S8 is retained as a repository-only prospective
diagram and is not part of the submitted supplement. The predefined quantities
checked against the frozen archives are listed in
`scripts/verify_manuscript_numbers.py`; that script does not parse every number
in the Word files.
