# Editorial revision record

Chronology of the figure and text revisions that this repository supports, and
what each left behind.

1. **31 Aug – 3 Sep 2026, first revision.** Main Figures 4–8 redrawn by
   `figure_scripts/manuscript/build_figures_04_to_08.py` at the published column width with
   per-panel PNG/SVG/PDF components and plot data; the AFM grating experiment
   moved to Supplementary Figure S7; the model-family radar added as a main
   figure. Section 3.2 describes the model classes and the evidence for primary
   M07; exact paired effects live in the Supplementary Material and the CSV
   archives. Red3 is shown without a registered-agreement claim because its
   orientation audit is ambiguous and its registered correlation is low. The
   editable PowerPoint deck (`scripts/build_editable_pptx.py`) followed, with
   native charts for every quantitative panel.
2. **5–6 Sep 2026, scientific editorial revision.** Figure 1 replaced by the
   three-panel acquisition / correction-strategies / acquisition-aware-inference
   schematic (editable source
   `figures/editable/figure_01_editable.pptx`); an
   interim draft moved the radar to Figure 5.
3. **8 Sep 2026, citation and figure review.** Figure 2 regenerated from
   `notebooks/F02_estimator_anatomy.ipynb` with equation labels (12–17) and
   (18–20); Figure 4 caption corrected to paired-record bootstrap resampling;
   captions of Figures 3, 5–8 rewritten to state what each panel does and does
   not show.
4. **9 Sep 2026, final corrections** (`JAP_manuscript_final_corrections.docx`,
   `JAP_supplement_final_correction.docx`). Figure order restored to the
   pipeline order (5 baselines and calibration, 6 Red3, 7 STM, 8 radar);
   Figure 2 redrawn. `figures/manuscript/` and `figures/supplementary/` hold
   the images exactly as embedded in these two files.
5. **9 Sep 2026, repository reorganisation.** The experimental measurements were
   added to `data/`, so all three reproduction levels now run from the snapshot
   alone. Computation and drawing were separated into `analysis/` and
   `figure_scripts/{manuscript,supplementary}/`; the frozen tables were
   consolidated into one `results/` tree; `figures/` was split into the images
   as submitted, the code's own output (`sources/`), the editable decks and the
   frozen figure inputs. The superseded notebooks `11_paper_figures` and
   `12_publication_revision` were removed, and Supplementary Section S14 was
   revised to match.

Open author actions recorded in the Word comments (not resolvable from the
repository): colour bars on Figure 3; metric names and the lateral-regularization
legend on Figure 5; a raw/calibrated legend inside Figure 6E; the "Registered
source" panel and scale bars of Figure 7; confirmation of the reference periods
behind Figure 8d; the final author list, contributions and funding;
collaborator data permissions (`docs/DATA_AVAILABILITY.md`); and the archival
DOI, tag and commit.
