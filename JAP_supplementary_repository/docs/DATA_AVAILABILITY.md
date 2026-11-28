# Data availability

## What the repository contains

The public GitHub copy of this folder contains:

- the deterministic synthetic generators and every reconstruction model
  (`spm_data/`, `spm_reconstruct/`, `spm_eval/`);
- the frozen archives — factorial runs, crash-case metrics, the disjoint
  uncertainty-calibration split, baseline, STM, AFM and real-data tables — in
  `results/`, and the analyses added in revision in `results/review/`
  ([`REVIEW_ANALYSES.md`](REVIEW_ANALYSES.md));
- the stored per-model reconstructions of the 21 AFM and 6 STM measurements
  and their summary tables (`data/*/kalman_results/`);
- the submitted figure assets, per-panel components and plot data, and the
  available figure-generation sources and editable decks (`figures/`).

The synthetic experiments can be recomputed using the documented notebooks and
scripts. Experimental metrics can be recomputed from the stored
reconstructions; rerunning the estimators on the measurements themselves needs
the raw files below. The legacy Supplementary Figure S2 layout is not fully
regenerable, although its numerical values are retained in the factorial archive.

## Raw experimental measurements (not in the public copy)

The 21 AFM height acquisitions (`data/afm_richard/raw/`) and the 6 STM images
(`data/stm_corrupt/raw/`) were acquired by collaborators. They are excluded
from version control (`.gitignore`: `data/**/raw/`) and are not publicly
redistributed. They are available from the corresponding author on reasonable
request and with the permission of the collaborators who acquired them.
`MANIFEST.sha256` still lists them, so a copy obtained on request can be
verified; `scripts/check_manifest.py` reports them as restricted when they are
absent. Layout and formats are documented in
[`../data/README.md`](../data/README.md).

Also not contained:

- intermediate JSONL checkpoints and run logs of long analyses (their final
  CSV/JSON outputs are included);
- the Word manuscript and Supplementary Material themselves, which are
  submitted through the journal system;
- the drawing script of the legacy Supplementary Figure S2 heat-map image
  (its values are the RTS-stage means of `results/factorial_ablation/`).

Code is released under the MIT licence (`LICENSE`). If a collaborator requires
different terms for the measurements, state them in `data/README.md` and in the
archived release.

## Code repositories and archival release

- Original reconstruction framework: `https://github.com/SergeiVKalinin/spm-reconstruction`
- Corresponding-author development repository: `https://github.com/1996suryamandalreddy-maker/spm-reconstruction`
- This supplement: `https://github.com/1996suryamandalreddy-maker/spm-reconstruction/tree/main/JAP_supplementary_repository`.
  AIP Publishing asks for datasets held in a DOI-issuing repository to be cited
  in the reference list; archive a tagged release on Zenodo (or equivalent) at
  acceptance and add that DOI to the statement and to `CITATION.cff`.

Still to assign (the manuscript statement is accurate without them):

- archive DOI: **TO BE ASSIGNED**
- GitHub release/tag: **TO BE ASSIGNED**
- exact commit SHA: **TO BE ASSIGNED**

## Interpretation

Including the opposite-pass acquisitions does not make them ground truth. A
real acquisition has no clean pixelwise reference, so the experimental evidence
rests on three physical constraints: the held-out opposite pass bounds
consistency between two independently corrupted measurements, not accuracy; the
reciprocal-space lattice peaks of a crystalline surface are invariant, so a
faithful linewise correction preserves them while lowering the streak
background between them; and a calibration grating's pitch and step height test
dimensional preservation relative to the raw reading. Section S14 of the
Supplementary Material states the same three constraints, and the permitted
interpretation of every experimental quantity is set out in
[`MODEL_SCOPE.md`](MODEL_SCOPE.md).
