# Manuscript claim-to-artifact map

| Manuscript topic | Primary code | Frozen evidence | Figure |
|---|---|---|---|
| Sequential S2 Kalman/RTS model | `spm_reconstruct/_base.py`, `spm_reconstruct/M07_S2_CT_G0_P1/model.py` | `results/synthetic/crash_metrics.csv` | `figures/manuscript/figure_02.png`, `figure_03.png` |
| Implemented quality weighting `R/q` | `spm_reconstruct/_base.py` | `analysis/results/factorial_effect_sizes.csv` | `figures/supplementary/figure_02b_quality_weighting_comparison.*` |
| Factorial component effects | `notebooks/08_factorial_ablation.ipynb`, `analysis/make_figure_04_factorial.py` | `results/factorial_ablation_runs_full_128x128_r5.csv`, `analysis/results/factorial_effect_sizes.csv` | `figures/manuscript/figure_04.png` |
| External blind/known-mask baselines | `analysis/run_baselines.py`, `analysis/baselines/` | `analysis/results/baseline_comparison.csv`, `baseline_hyperparameters.json` | `figures/manuscript/figure_05.png` |
| Held-out uncertainty calibration | `notebooks/09_uncertainty_calibration.ipynb` | `results/uncertainty_calibration/decision_summary.json`, coverage tables | `figures/manuscript/figure_05.png` |
| Bidirectional consistency | `analysis/diagnose_real_consistency.py` | `results/real_data_validation/`, `analysis/results/real_consistency_diagnosis.csv` | `figures/manuscript/figure_06.png`, supplementary consistency figure |
| STM lattice preservation | `analysis/stm_lattice.py`, `analysis/run_stm_lattice.py` | `analysis/results/stm_lattice_metrics.csv` | `figures/manuscript/figure_07.png` |
| Artifact-resolved radar comparison | `analysis/publication_figures.py`, `notebooks/12_publication_revision.ipynb` | `results/factorial_ablation_runs_full_128x128_r5.csv`, `figures/publication/plot_data/figure08_radar_scores.csv` | main Figure 8 |
| AFM calibration metrology | `analysis/afm_calibration.py`, `analysis/run_afm_calibration.py`, `analysis/publication_figures.py` | `analysis/results/afm_calibration_metrology.csv` | supplementary Figure S7 |
| Exploratory P2 diagnostics | `spm_reconstruct/M08_S2_CT_G0_P2/model.py`, related P2 variants | factorial and real-data decision summaries | `figures/supplementary/figure_06_experimental_diagnostics.*` |

The manuscript figure directory contains the exact raster images embedded in the revised Word manuscript, extracted in figure order. The supplementary directory contains both PNG previews and vector PDFs.
