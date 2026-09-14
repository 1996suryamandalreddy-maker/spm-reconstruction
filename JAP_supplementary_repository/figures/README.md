# Figures

Five folders, each holding one kind of thing:

| Folder | What is in it | Where it comes from |
|---|---|---|
| `manuscript/` | the eight main-text figures **exactly as they appear in the submitted manuscript** — `figure_01.png` … `figure_08.png`, byte-identical to the images stored inside `JAP_manuscript_final_corrections.docx` | the submitted Word file; never overwritten by a rerun |
| `supplementary/` | the eight supplementary figures exactly as they appear in the submitted Supplementary Material — `figure_S1` … `figure_S8` (S2 is a TIFF in that document and is kept as one) | the submitted Word file; never overwritten by a rerun |
| `sources/` | everything the repository's figure scripts write: one vector **PDF per figure**, `figure_04.svg`, the individual panels in `components/`, the plotted numbers in `plot_data/`, and the provenance records `assembly.json`, `captions.json`, `source_hashes.json` | `figure_scripts/` (see the table below); recreated by rerunning them |
| `editable/` | the two PowerPoint files: `figure_01_editable.pptx` (the Figure 1 schematic) and `figures_4_5_7_editable.pptx` with its `figures_4_5_7_assembly_map.json` | `scripts/build_editable_pptx.py`, from `sources/` |
| `inputs/` | the two frozen inputs the figure scripts read rather than recompute: `figure_02_crash_case.npz` (the seed-16 crash case, checked bit for bit by `notebooks/F02`) and `figure_03_crash_examples.png` (the montage written by `notebooks/07`) | earlier notebook runs; treated as fixed evidence |

**Why the PDFs are separate from the images.** `manuscript/` and
`supplementary/` are a *record of what was submitted*: raster images, in the
resolution and encoding Word stored them. `sources/` is the *code's output*:
the same artwork as vector PDF, at the published column width, plus the panels
and numbers behind it. Keeping the two apart means a rerun can never quietly
change the record of what the journal received, and a reviewer can always see
both what was published and what the code produces.

**How closely the two agree.** The published figures were laid out and
relabelled in Word after the pipeline drew them, so most are the same artwork
with different lettering, colour choices or panel proportions rather than the
identical picture. The table says which is which.

## Main text

| Figure | Drawn by | `sources/` file | Relation to the submitted image |
|---|---|---|---|
| 1 | no script — schematic | `editable/figure_01_editable.pptx` | the editable source of the schematic; the micrograph thumbnails inside it are pictures |
| 2 | `figure_scripts/manuscript/figure_02_estimator_anatomy.py`; `notebooks/F02` | `figure_02.pdf` | same case and same four panels; the submitted figure was redrawn for the final revision (different panel proportions, and the S6 curve is labelled as a parabolic bridge) |
| 3 | `figure_scripts/manuscript/figure_03_crash_reconstructions.py`; `notebooks/F03` | `figure_03.pdf` | same montage and same two curves; the submitted figure was re-laid out for the final revision |
| 4 | `figure_scripts/manuscript/figure_04_paired_effects.py` | `figure_04.pdf`, `figure_04.svg`, `components/04_*.png`, `plot_data/figure04_effects.csv` | same forest plots and same values; panel letters and the legend were restyled |
| 5 | `build_figures_04_to_08.py:figure5` (panels from `figure_05_baseline_panels.py`) | `figure_05.pdf`, `components/05_*.png`, `plot_data/figure05_{benchmark,coverage}.csv` | same five panels; the submitted version is more compact |
| 6 | `build_figures_04_to_08.py:figure6` | `figure_06.pdf`, `components/06_*.png`, `plot_data/figure06_processing.json` | same four columns and the same two passes; the submitted version uses a grey colour map and different column titles |
| 7 | `build_figures_04_to_08.py:figure7`, `analysis/stm_lattice.py` | `figure_07.pdf`, `components/07_*.png`, `plot_data/figure07_lattice.csv` | same panels and values; panel (d) was relabelled |
| 8 | `build_figures_04_to_08.py:figure8` | `figure_08.pdf`, `components/08_*.png`, `plot_data/figure08_radar_scores.csv` | same three radars; the legend was rewritten |

## Supplementary Material

| Figure | Drawn by | `sources/` file | Relation to the submitted image |
|---|---|---|---|
| S1 | `figure_scripts/supplementary/figure_S1_quality_weighting.py` | `figure_S1.{pdf,png}` | **the PNG is byte-identical** to the submitted image |
| S2 | not archived — the drawing script for this legacy heat-map image was not kept | — | the values behind it are the RTS-stage means of `results/factorial_ablation/factorial_ablation_runs_full_128x128_r5.csv` |
| S3 | `figure_S3_coverage_by_case_set.py` | `figure_S3.{pdf,png}` | **byte-identical** |
| S4 | `figure_S4_consistency_designs.py` | `figure_S4.{pdf,png}` | **byte-identical** |
| S5 | `figure_S5_paired_pass_workflow.py` | `figure_S5.{pdf,png}` | same six panels of the same M28 result; the submitted version was relabelled and converted to µm with scale bars |
| S6 | `figure_S6_stm_diagnostic.py` | `figure_S6.{pdf,png}` | same four panels; the submitted image is a lower-resolution export |
| S7 | `build_figures_04_to_08.py:figureS7` (panels from `figure_S7_calibration_panels.py`) | `figure_S7.pdf`, `components/S7_*.png` | same four panels; panel letters and the legend were restyled |
| S8 | `figure_S8_coupled_twins.py` | `figure_S8.{pdf,png}` | **byte-identical** |

For the four byte-identical cases the script reproduces the submitted image
exactly; for the rest the `sources/` file is the artwork the submitted figure
was made from. `docs/FIGURE_MAP.md` adds the data each figure reads and whether
it needs the experimental measurements in `data/`.

## Rerunning

Every figure script writes into `sources/` and nowhere else, so a rerun
overwrites only generated files. `figure_scripts/README.md` lists the scripts;
`scripts/build_editable_pptx.py` then rebuilds `editable/` from `sources/`, and
`scripts/verify_editable_deck.py` checks the deck's chart data against
`sources/plot_data/`. The self-contained notebooks `F02`–`F07` rebuild Figures
2–7 end to end with their own provenance records, into
`figures/notebook_output/` (created on run, not shipped).
