# Data availability

## What the repository contains

The repository snapshot contains the records used for the manuscript's
numerical analyses and figures:

- the deterministic synthetic generators and every reconstruction model
  (`spm_data/`, `spm_reconstruct/`, `spm_eval/`);
- the frozen archives — factorial runs, crash-case metrics, the disjoint
  uncertainty-calibration split, baseline, STM, AFM and real-data tables — in
  `results/`;
- **the experimental measurements**: 21 AFM height acquisitions and 6 STM
  images, with the stored per-model reconstruction arrays the real-data tables
  were computed from, in `data/` (about 240 MB; layout and formats in
  [`../data/README.md`](../data/README.md));
- the submitted figure assets, per-panel components and plot data, and the
  available figure-generation sources and editable decks (`figures/`).

The synthetic experiments can be recomputed using the documented notebooks and
scripts. Experimental metrics can be recomputed from the included measurements
and stored reconstructions; this is distinct from rerunning every estimator on
every raw acquisition. The legacy Supplementary Figure S2 layout is not fully
regenerable, although its numerical values are retained in the factorial archive.

## Not contained

- Intermediate JSONL checkpoints and run logs of long analyses (their final
  CSV/JSON outputs are included).
- The Word manuscript and Supplementary Material themselves, which are
  submitted through the journal system.
- The drawing script of the legacy Supplementary Figure S2 heat-map image
  (its values are the RTS-stage means of `results/factorial_ablation/`).

## Permissions to confirm before public release

The experimental data were acquired by collaborators. Their permission to
redistribute under the repository licence must be confirmed and stated in the
manuscript's data-availability statement:

- AFM acquisitions in `data/afm_richard/` (Richard);
- STM images in `data/stm_corrupt/` (collaborator-provided);
- sample and instrument metadata that may be released (the `header` of each
  AFM pickle records scan size and rate; the STM readme records bias, current
  and field of view).

Code is released under the MIT licence (`LICENSE`). If a collaborator requires
different terms for the measurements, state them in `data/README.md` and in the
archived release.

## Code repositories and archival release

- Original reconstruction framework: `https://github.com/SergeiVKalinin/spm-reconstruction`
- Corresponding-author development repository: `https://github.com/1996suryamandalreddy-maker/spm-reconstruction`
- This supplement: the `JAP_supplementary_repository` folder, to be tagged and
  archived (Zenodo or equivalent) at submission.

Placeholders to fill in the manuscript, the Supplementary Material and
`CITATION.cff`:

- archive DOI: **TO BE ASSIGNED**
- GitHub release/tag: **TO BE ASSIGNED**
- exact commit SHA: **TO BE ASSIGNED**
- data-access contact (corresponding author): **TO BE CONFIRMED**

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
