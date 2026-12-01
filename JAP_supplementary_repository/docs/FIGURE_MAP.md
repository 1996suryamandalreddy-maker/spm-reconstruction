# Figure-to-code-and-data map

Every figure in the manuscript and Supplementary Material, with the script or
notebook that draws it, the frozen data it reads, the exported components, and
whether it can be rebuilt from this repository.

`R` = rebuilt from frozen synthetic archives and code alone.
`D` = rebuilt from code plus the experimental measurements in `data/`
(distributed; see [`DATA_AVAILABILITY.md`](DATA_AVAILABILITY.md)).
`—` = embedded image only; no generator is archived.

## Main text

| Figure | Drawn by | Reads | Components and plot data | Level |
|---|---|---|---|---|
| 1 Acquisition-aware reconstruction workflow | hand-drawn schematic, panels (a)–(c) | — | `figures/manuscript/figure_01.png` | — |
| 2 Mathematical anatomy of the reconstruction | `notebooks/F02_estimator_anatomy.ipynb`; script `figure_scripts/manuscript/figure_02_estimator_anatomy.py` (root) | `figure_scripts/figure_case_data.py` (seed 16, 200 × 64, 18-line gap); `figures/inputs/figure_02_crash_case.npz` (bit-exact check) | written by the notebook to `figures/notebook_output/` (figure, panel CSVs, provenance JSON; not shipped) | R |
| 3 Controlled synthetic crash reconstructions | `notebooks/F03_crash_ground_truth.ipynb` (definitions from `07_crash_ground_truth.ipynb`); script `figure_scripts/manuscript/figure_03_crash_reconstructions.py` (root) | `results/synthetic/crash_metrics.csv`, `case_manifest.csv` | written by the notebook to `figures/notebook_output/` (not shipped); `figures/inputs/figure_03_crash_examples.png` montage | R |
| 4 Paired component effects on RMSE | `figure_scripts/manuscript/figure_04_paired_effects.py` (called by `figure_scripts/manuscript/build_figures_04_to_08.py`); `notebooks/F04_paired_component_effects.ipynb` | `results/factorial_ablation/factorial_effect_sizes.csv`; `results/factorial_ablation/factorial_ablation_runs_full_128x128_r5.csv` | `figures/sources/figure_04.{pdf,svg}`; `components/04_{A,B,C,legend}.png`; `plot_data/figure04_effects.csv` | R |
| 5 Matched M07 comparison with interpolation and classical baselines; M07 and M07-SR calibration (revised) | `figure_scripts/review/figure_review_m07_baselines.py` | `results/review/m07_crash_benchmark.csv`, `m07_crash_detection.csv`, `m07_calibration_*.csv`, `m07_sr_calibration_*.csv` | `figures/sources/review/figure_review_m07_baselines.{pdf,png}` | R |
| S8 (submitted Fig. 5) External baselines and interval calibration | `figure_scripts/manuscript/build_figures_04_to_08.py:figure5` via `figure_scripts/manuscript/figure_05_baseline_panels.py`; `notebooks/F05_external_baselines_calibration.ipynb` (re-derives the whole held-out calibration) | `results/baselines/baseline_comparison.csv`, `results/synthetic/crash_metrics.csv`, `results/uncertainty_calibration/coverage_comparison_heldout.csv` | `figures/sources/figure_05.pdf`; `components/05_{A..E,legend}.png`, `05_image_0..6.png`, `05_error_1..6.png`; `plot_data/figure05_benchmark.csv`, `figure05_coverage.csv` | R |
| 6 Single-pass M07 diagnostics for Red3 AFM data | `figure_scripts/manuscript/build_figures_04_to_08.py:figure6`; `notebooks/F06_red3_single_pass_diagnostics.ipynb` | `data/afm_richard/raw/250315_Red3_MOBO.pickle`, stored `*_M07_*.npz`, `results/real_data_validation/` audit tables | `figures/sources/figure_06.pdf`; `components/06_images.png`, `06_image_{row}_{col}.png`; `plot_data/figure06_processing.json` | D |
| 7 Lattice preservation in real STM data | `figure_scripts/manuscript/build_figures_04_to_08.py:figure7`, `analysis/stm_lattice.py`; `notebooks/F07_stm_lattice_preservation.ipynb` | `data/stm_corrupt/raw/*.npy`, `data/stm_corrupt/kalman_results/*.npz`, `results/stm_lattice/stm_lattice_metrics.csv` | `figures/sources/figure_07.pdf`; `components/07_{A,B,C,D}.png`, `07_real_*`, `07_fft_*`; `plot_data/figure07_lattice.csv` | panel a: D · b–d: R |
| 8 Artifact-resolved model-family comparison (radar) | `figure_scripts/manuscript/build_figures_04_to_08.py:figure8` | `results/factorial_ablation/factorial_ablation_runs_full_128x128_r5.csv` | `figures/sources/figure_08.pdf`; `components/08_{0,1,2,legend}.png`; `plot_data/figure08_radar_scores.csv` | R |

## Supplementary Material

| Figure | Drawn by | Reads | Shipped files | Level |
|---|---|---|---|---|
| S1 Observation-quality weighting | `figure_scripts/supplementary/figure_S1_quality_weighting.py` | analytic | `figures/supplementary/figure_S1.{png,pdf}` | R |
| S2 Model-family heat maps and runtime | legacy image; the values are the RTS-stage means of the factorial run archive | `results/factorial_ablation/` (`notebooks/08_factorial_ablation.ipynb`) | `figures/supplementary/figure_S2.tif` | — (values R) |
| S3 Coverage by evaluation set | `figure_scripts/supplementary/figure_S3_coverage_by_case_set.py` | `results/uncertainty_calibration/`, `results/baselines/uncertainty_comparison.csv` | `figures/supplementary/figure_S3.{png,pdf}` | R |
| S4 Paired-pass comparison designs | `figure_scripts/supplementary/figure_S4_consistency_designs.py` | `results/real_data_validation/real_consistency_diagnosis.csv` | `figures/supplementary/figure_S4.{png,pdf}` | R |
| S5 Exploratory M28 paired-pass workflow | `figure_scripts/supplementary/figure_S5_paired_pass_workflow.py` | `data/afm_richard/` raw and stored arrays | `figures/supplementary/figure_S5.png` | D |
| S6 Qualitative M07 STM diagnostic | `figure_scripts/supplementary/figure_S6_stm_diagnostic.py` | `data/stm_corrupt/` | `figures/supplementary/figure_S6.png` | D |
| S7 AFM calibration grating | `figure_scripts/manuscript/build_figures_04_to_08.py:figureS7`, `analysis/afm_calibration.py`, `figure_scripts/supplementary/figure_S7_calibration_panels.py` | `results/afm_calibration/afm_calibration_metrology.csv` (panels b–d); `data/afm_richard/` grating acquisitions and stored M08 arrays (panel a) | `figures/supplementary/figure_S7.png`; `figures/sources/figure_S7.pdf`, `components/S7_*.png` | a: D · b–d: R |
| S8 Submitted Fig. 5 (M10 baselines, M08 calibration) | see the main-text table, row "S8 (submitted Fig. 5)" | | `figures/supplementary/figure_S8.png` | R |
| S9 Preservation and recovery on real AFM acquisitions | `figure_scripts/review/figure_review_real_scans.py` | `results/review/real_injection.csv`, `real_grating_preservation.csv` (computed from `data/afm_richard/raw/` by `analysis/run_review_real_scans.py`) | `figures/supplementary/figure_S9.png`; `figures/sources/review/figure_review_real_scans.{pdf,png}` | R (recomputation: D) |
| S10 Settings and sensitivity | `figure_scripts/review/figure_review_sensitivity.py` | `results/review/sensitivity_*.csv` | `figures/supplementary/figure_S10.png`; `figures/sources/review/figure_review_sensitivity.{pdf,png}` | R |
| S11 Reliability criteria | `figure_scripts/review/figure_review_reliability.py` | `results/review/reliability_*.csv` | `figures/supplementary/figure_S11.png`; `figures/sources/review/figure_review_reliability.{pdf,png}` | R |

`figures/manuscript/` and `figures/supplementary/` hold the figures exactly as
stored in the revised manuscript and Supplementary Material. Everything the figure scripts
write goes to `figures/sources/`; `figures/README.md` records, per figure, how
closely the archived and generated assets agree.

## Editable PowerPoint deck

Not shipped; built on demand. `scripts/build_editable_pptx.py` assembles
`figures/editable/figures_4_5_7_editable.pptx` from the components
above (slides for Figures 4, 7 and the submitted Figure 5, now S8);
`figure_scripts/review/build_figure5_editable_pptx.py` builds the revised Figure 5.
`figures/editable/figures_4_5_7_assembly_map.json` records, slide by slide, which
objects are native PowerPoint charts, text and shapes and which are movable
raster panels:

| Slide | Native chart objects | Movable raster panels |
|---|---|---|
| Figure 4 | all three panels (A, B, C) as XY scatter charts with embedded worksheets: five interval polylines with end caps plus five marker series each | none |
| Figure 5 | panels B, C, D and E (log axes are real OOXML log axes; panel D adds an overlaid scatter chart for the roughness-bias diamonds) | panel A only: seven height tiles and six absolute-error strips, each a separate picture |
| Figure 7 | — | panels B, C, D |

`scripts/verify_editable_deck.py` re-reads the deck's embedded chart caches
straight from its XML and compares every series with the quantities recomputed
from `figures/sources/plot_data/`; it covers 44 series groups across the
eight chart parts.

Panel letters, category labels, tick labels, axis titles, legend swatches,
gridlines, zero rules, group separators and the provenance line on every
slide are native text, connectors and shapes. The composed figure PDF (and SVG
for Figure 4) is the vector source of every raster panel. On the Figure 4 slide the
abscissae are symlog-transformed (linthresh 5, linscale 0.9) before they
enter the worksheet, because PowerPoint axes are linear or log10 only; the
tick labels are text boxes at the transformed tick positions and the
untransformed effect sizes remain in `plot_data/figure04_effects.csv`. Tick
labels inside a raster panel are part of that image.

## Verification

| Script | Checks |
|---|---|
| `scripts/smoke_test.py` | the implementation runs and returns finite, correctly shaped outputs |
| `scripts/verify_frozen_results.py` | headline archive values and required files |
| `scripts/verify_manuscript_numbers.py` | all 56 numerical values quoted in the manuscript and Supplementary Material, recomputed from the frozen archives |
| `scripts/verify_editable_deck.py` | every chart series in the editable deck against the plot data |
| `scripts/check_manifest.py` | SHA-256 integrity of every distributed file, data included |

## Rendering at the published width

`figure_scripts/manuscript/build_figures_04_to_08.py` defines `COLUMN_WIDTH_IN = 6.69` and a `SCALE`
factor that maps the 9 in layout the panel rectangles were written for onto that
width. Every panel is therefore drawn at the size it will occupy on the page and
is not rescaled at placement, which is what keeps label type at or above the
8-point minimum of the AIP graphics requirements. Composed figures are written at
600 dpi. `figure_scripts/manuscript/figure_04_paired_effects.py` draws Figure 4 directly at 6.69 in with the
same rule.
