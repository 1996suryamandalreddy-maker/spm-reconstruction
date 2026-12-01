# Figures

Four folders, each holding one kind of thing:

| Folder | What is in it | Where it comes from |
|---|---|---|
| `manuscript/` | the eight main-text figures **exactly as they are stored in the revised manuscript** — `figure_01.png` … `figure_08.png` | extracted from the revised Word file; never overwritten by a rerun |
| `supplementary/` | the eleven supplementary figures **exactly as they are stored in the revised Supplementary Material** — `figure_S1` … `figure_S11` (S2 is a TIFF in that document and is kept as one) | extracted from the revised Word file; never overwritten by a rerun |
| `sources/` | everything the repository's figure scripts write: one vector **PDF per figure** (plus full-resolution PNGs where the script writes them), `figure_04.svg`, the individual panels in `components/`, the plotted numbers in `plot_data/`, the figures added in revision in `review/`, and the provenance records `assembly.json`, `captions.json`, `source_hashes.json` | `figure_scripts/` (see the tables below); recreated by rerunning them |
| `inputs/` | the two frozen inputs the figure scripts read rather than recompute: `figure_02_crash_case.npz` (the seed-16 crash case, checked bit for bit by `notebooks/F02`) and `figure_03_crash_examples.png` (the montage written by `notebooks/07`) | earlier notebook runs; treated as fixed evidence |

**Why the images are separate from the script output.** `manuscript/` and
`supplementary/` are a *record of what the journal receives*: raster images, in
the resolution and encoding Word stored them (Word down-samples most
supplementary images to about 1500 px wide). `sources/` is the *code's output*:
the same artwork as vector PDF or full-resolution PNG, plus the panels and
numbers behind it. Keeping the two apart means a rerun can never quietly change
the record, and a reviewer can always see both what was published and what the
code produces. The images of the originally submitted version are in the git
history (commit `a72d36f`).

**`sources/components/` is needed.** Besides being the panels of Figures 4–8
and S7, the image components of Figure 6 and Figure S7 are what
`build_figures_04_to_08.py` reuses when the raw AFM measurements (not in the
public copy; `docs/DATA_AVAILABILITY.md`) are absent.

**Editable PowerPoint files are not shipped.** `scripts/build_editable_pptx.py`
(Figures 4, 5 of the submitted version and 7) and
`figure_scripts/review/build_figure5_editable_pptx.py` (revised Figure 5) build
them on demand into `figures/editable/`; `scripts/verify_editable_deck.py`
checks a built deck's chart data against `sources/plot_data/`. Figure 1 is a
hand-drawn schematic with no generator.

## Main text (revised manuscript)

| Figure | Drawn by | `sources/` file | Relation to the image in `manuscript/` |
|---|---|---|---|
| 1 | no script — hand-drawn schematic | — | panels (a)–(c) as in the caption |
| 2 | `figure_scripts/manuscript/figure_02_estimator_anatomy.py`; `notebooks/F02` | `figure_02.pdf` | same case and same four panels; the published figure was redrawn (different panel proportions, and the S6 curve is labelled as a parabolic bridge) |
| 3 | `figure_scripts/manuscript/figure_03_crash_reconstructions.py`; `notebooks/F03` | `figure_03.pdf` | same montage and same two curves; the published figure was re-laid out |
| 4 | `figure_scripts/manuscript/figure_04_paired_effects.py` | `figure_04.pdf`, `figure_04.svg`, `components/04_*.png`, `plot_data/figure04_effects.csv` | same forest plots and same values; panel letters and the legend were restyled |
| 5 | `figure_scripts/review/figure_review_m07_baselines.py` (matched M07 comparison, added in revision) | `review/figure_review_m07_baselines.{pdf,png}` | same five panels and values; the manuscript image is the assembled, more compact export |
| 6 | `build_figures_04_to_08.py:figure6` | `figure_06.pdf`, `components/06_*.png`, `plot_data/figure06_processing.json` | same four columns and the same two passes; the published version uses a grey colour map and different column titles |
| 7 | `build_figures_04_to_08.py:figure7`, `analysis/stm_lattice.py` | `figure_07.pdf`, `components/07_*.png`, `plot_data/figure07_lattice.csv` | same panels and values; panel (d) was relabelled |
| 8 | `build_figures_04_to_08.py:figure8` | `figure_08.pdf`, `components/08_*.png`, `plot_data/figure08_radar_scores.csv` | same three radars; the legend was rewritten |

## Supplementary Material (revised)

| Figure | Drawn by | `sources/` file | Relation to the image in `supplementary/` |
|---|---|---|---|
| S1 | `figure_scripts/supplementary/figure_S1_quality_weighting.py` | `figure_S1.{pdf,png}` | same image; the supplementary copy is Word's down-sampled version |
| S2 | not archived — the drawing script for this legacy heat-map image was not kept | — | the values behind it are the RTS-stage means of `results/factorial_ablation/factorial_ablation_runs_full_128x128_r5.csv` |
| S3 | `figure_S3_coverage_by_case_set.py` | `figure_S3.{pdf,png}` | same image, down-sampled by Word |
| S4 | `figure_S4_consistency_designs.py` | `figure_S4.{pdf,png}` | same image, down-sampled by Word |
| S5 | `figure_S5_paired_pass_workflow.py` | `figure_S5.{pdf,png}` | same six panels of the same M28 result; the published version was relabelled and converted to µm with scale bars |
| S6 | `figure_S6_stm_diagnostic.py` | `figure_S6.{pdf,png}` | same four panels; the published image is a lower-resolution export |
| S7 | `build_figures_04_to_08.py:figureS7` (panels from `figure_S7_calibration_panels.py`) | `figure_S7.pdf`, `components/S7_*.png` | same four panels; panel letters and the legend were restyled |
| S8 | `build_figures_04_to_08.py:figure5` (panels from `figure_05_baseline_panels.py`) | `figure_05.pdf`, `components/05_*.png`, `plot_data/figure05_{benchmark,coverage}.csv` | the main-text Figure 5 of the submitted version (M10 baselines, M08 calibration), kept in the supplement so that Sec. S6 and Table S5 stay traceable; byte-identical to the submitted manuscript image |
| S9 | `figure_scripts/review/figure_review_real_scans.py` | `review/figure_review_real_scans.{pdf,png}` | **byte-identical** |
| S10 | `figure_scripts/review/figure_review_sensitivity.py` | `review/figure_review_sensitivity.{pdf,png}` | same image, down-sampled by Word |
| S11 | `figure_scripts/review/figure_review_reliability.py` | `review/figure_review_reliability.{pdf,png}` | same image, down-sampled by Word |

`docs/FIGURE_MAP.md` adds the data each figure reads and whether it needs the
raw measurements; `docs/REVIEW_ANALYSES.md` covers the figures added in revision.

## Rerunning

Every figure script writes into `sources/` and nowhere else, so a rerun
overwrites only generated files. `figure_scripts/README.md` lists the scripts.
The self-contained notebooks `F02`–`F07` rebuild Figures 2–7 of the submitted
numbering end to end with their own provenance records, into
`figures/notebook_output/` (created on run, not shipped).
