# Figure scripts (drawing only)

Every figure of the manuscript and the Supplementary Material that has an
archived generator is drawn here. These scripts read frozen tables from
`../results/` and measurements from `../data/`; they compute nothing that is
quoted in the paper — that lives in `../analysis/`. All of them write into
`../figures/sources/` and nowhere else, so a rerun never touches the images
embedded in the submitted documents (`../figures/manuscript/`,
`../figures/supplementary/`). Run from the repository root.

Shared modules: `figure_style.py` (fonts, palette, panel labels and the `save`
helper that writes the PDF and a 600 dpi PNG side by side) and
`figure_case_data.py` (the frozen seed-16 crash case behind Figure 2, cached in
`../figures/inputs/figure_02_crash_case.npz`).

## `manuscript/`

| Script | Figure | Writes to `figures/sources/` |
|---|---|---|
| `figure_02_estimator_anatomy.py` | 2 | `figure_02.{pdf,png}` |
| `figure_03_crash_reconstructions.py` | 3 | `figure_03.{pdf,png}` (places `figures/inputs/figure_03_crash_examples.png` in panel a) |
| `figure_04_paired_effects.py` | 4 | `figure_04.{pdf,svg}`, `components/04_*.png`, `plot_data/figure04_effects.csv` |
| `figure_05_baseline_panels.py` | 5 (panels) | panel drawers imported by the builder; standalone run writes `figure_05_external_baselines.{pdf,png}` |
| `build_figures_04_to_08.py` | 4–8 and S7 | `figure_04…08.pdf`, `figure_S7.pdf`, every `components/*.png`, `plot_data/*`, `assembly.json`, `source_hashes.json` |

Figure 1 is a schematic with no generator; its editable source is
`figures/editable/figure_01_editable.pptx`.

## `supplementary/`

| Script | Figure | Writes to `figures/sources/` |
|---|---|---|
| `figure_S1_quality_weighting.py` | S1 | `figure_S1.{pdf,png}` |
| `figure_S3_coverage_by_case_set.py` | S3 | `figure_S3.{pdf,png}` |
| `figure_S4_consistency_designs.py` | S4 | `figure_S4.{pdf,png}` |
| `figure_S5_paired_pass_workflow.py` | S5 | `figure_S5.{pdf,png}` |
| `figure_S6_stm_diagnostic.py` | S6 | `figure_S6.{pdf,png}` |
| `figure_S7_calibration_panels.py` | S7 (panels) | panel drawers imported by `manuscript/build_figures_04_to_08.py`, which composes S7 |
| `figure_S8_coupled_twins.py` | S8 | `figure_S8.{pdf,png}` |

Figure S2 has no archived drawing script; its values are the RTS-stage means of
`results/factorial_ablation/`.

`figures/README.md` records, per figure, how closely each script's output
matches the image in the submitted document — four of the supplementary scripts
reproduce it byte for byte, the rest produce the artwork it was made from.

The self-contained notebooks `notebooks/F02`–`F07` rebuild Figures 2–7 end to
end, assert agreement with the frozen archives, and write to
`figures/notebook_output/` with a provenance record.
