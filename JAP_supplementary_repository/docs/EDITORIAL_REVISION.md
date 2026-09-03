# Editorial revision record

This snapshot supports the revised main-text Figures 4–8 and Supplementary Figure S7.

- Main Section 3.2 describes the model classes, the intended role of each component, and the evidence supporting primary M07. Exact paired effects are retained in the Supplementary Material and CSV archives.
- Figure 5 uses one held-out case set for its raw-versus-calibrated coverage panel. The separate Gaussian-process comparison remains segregated because it uses twelve crash-gap cases.
- Red3 is shown without a registered-agreement claim because its orientation audit is ambiguous and its registered correlation is low.
- Main Figure 7 uses primary M07, credits Azra in the manuscript, and moves sample/acquisition details to the caption. The supplied metadata do not record Ge concentration.
- The AFM grating experiment is Supplementary Figure S7. Main Figure 8 is the artifact-resolved radar comparison requested as an alternative; its normalization and limitations are stated in the caption.
- `analysis/publication_figures.py` exports each panel as PNG, SVG, and PDF, as well as plot-data CSV files and assembled PNG/PDF figures. `scripts/build_editable_figures.mjs` assembles movable figure components and editable panel labels in PowerPoint.

The revision deliberately does not invent Richard's contribution or addition date, Azra's full name and affiliation, data permissions, or an archive DOI. These require author confirmation and are listed in `publication_revision/AUTHOR_ACTIONS.txt` outside the reviewer snapshot.
