# Repository layout

This is a self-contained archival supplement, not a copy of the authors'
working directory.

```
JAP_supplementary_repository/
├── README.md                 start here: quick start, map, key commands
├── pyproject.toml            installable package (numpy, pandas, scipy, matplotlib, Pillow)
├── LICENSE, CITATION.cff, MANIFEST.sha256
├── spm_data/                 synthetic surfaces, artifacts, scan data structures
├── spm_reconstruct/          shared Kalman/RTS core (_base.py) + 12 model variants M01…M28
├── spm_eval/                 image, spectral, uncertainty and reporting metrics
├── data/                     experimental measurements and stored reconstructions (README inside)
│   ├── afm_richard/{raw,kalman_results}/
│   └── stm_corrupt/{raw,kalman_results}/
├── results/                  frozen tables, one folder per experiment (README inside)
├── analysis/                 computation only: run_* scripts -> results/, metric libraries (README inside)
│   └── baselines/            TV, NLM, CS, GP baselines
├── figure_scripts/           drawing only (README inside)
│   ├── manuscript/           Figures 2-8 (build_figures_04_to_08.py composes 4-8 and S7)
│   ├── supplementary/        Figures S1, S3-S8
│   └── figure_style.py, figure_case_data.py
├── notebooks/                07-10 produced four results/ archives; F02-F07 verify and redraw
│                             Figures 2-7; 11-12 kept per Supplementary S14 (README inside)
├── figures/                  (README inside)
│   ├── manuscript/           Figures 1-8 exactly as submitted
│   ├── supplementary/        Submitted Figures S1-S7 plus a repository-only prospective diagram
│   ├── sources/              what figure_scripts/ writes: vector PDFs, components/, plot_data/
│   ├── editable/             the two PowerPoint files
│   └── inputs/               frozen inputs the figure scripts read
├── scripts/                  smoke test, verification and deck-building utilities
└── .github/workflows/ci.yml  smoke test + frozen-result + manifest check on every push
```

An asset is included when it implements an equation or model axis described in
the paper, produces a manuscript or supplementary result, records a split,
seed, parameter, decision or headline value, provides a final figure or its
editable source, or helps a reviewer locate and verify the evidence.

Excluded: caches, temporary renders, superseded decks and drafts, environment
directories, intermediate JSONL checkpoints and logs, and unrelated proposals.
Notebook execution outputs were removed because they contained machine-specific
paths and duplicated frozen results. The figure notebooks' `figures/notebook_output/` is not shipped either; it is
recreated by running the notebook. `figures/sources/` **is** shipped, because a
reviewer should be able to read the vector figures and the plotted numbers
without rerunning anything.

`MANIFEST.sha256` lists every distributed file with its SHA-256; run
`python scripts/check_manifest.py` after download. The journal release should be
generated from a tagged commit and assigned a DOI.
