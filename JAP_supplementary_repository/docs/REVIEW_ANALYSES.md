# Analyses added in response to the reviewers (Nov 2026)

Nothing in `spm_reconstruct/`, the frozen `results/` tables or the submitted
figures was changed. Every new computation lives in the files below and writes
only to `results/review/` and `figures/sources/review/`.

| Reviewer comment | Script (`analysis/`) | Output (`results/review/`) | Figure script (`figure_scripts/review/`) | Supplement |
|---|---|---|---|---|
| 2.1, 2.2 matched M07 baselines; line interpolation with detected and true masks | `run_review_m07_benchmark.py` | `m07_crash_benchmark.csv`, `m07_crash_detection.csv` | `figure_review_m07_baselines.py` (proposed main-text Fig. 5) | S16, Table S10 |
| 2.1 held-out calibration of M07 and M07-SR, transfer to the crash benchmark | `run_review_m07_calibration.py` | `m07_calibration_*.csv`, `m07_sr_calibration_*.csv` | same | S16, Table S11 |
| 2.3 clean grating scans, injected failures, registered retrace reference | `run_review_real_scans.py` | `real_clean_scans.csv`, `real_grating_preservation.csv`, `real_injection.csv`, `real_registration.csv` | `figure_review_real_scans.py` | S17, Table S12, Fig. S9 |
| 2.4 normalization, thresholds, filter parameters, noise, sampling | `run_review_sensitivity.py` | `sensitivity_*.csv` | `figure_review_sensitivity.py` | S18, Table S13, Fig. S10 |
| 2.5 gap length / correlation length, calibrated decisions, alteration map, persistent tip change | `run_review_reliability.py` | `reliability_*.csv` | `figure_review_reliability.py` | S19, Table S14, Fig. S11 |

Shared code: `analysis/review_common.py`

* `run_m07(scan, quality=None)` - the published M07; with an explicit quality
  map it runs the same S2 filter and RTS smoother on that map (known-mask mode).
  With `quality` equal to M07's own final quality it reproduces M07 exactly.
* `line_interpolate(image, mask)` - linear slow-axis interpolation over masked pixels.
* `build_quality_robust`, `estimate_process_scale`, `run_m07_adaptive` - the
  self-referenced settings evaluated as M07-SR (robust z-score thresholds,
  z0 = 6, a = 1.5; sigma_s from accepted-line increments, sigma_sk = sigma_s / 2).
* `restore_intact` - M07 estimate on flagged lines, measurement elsewhere.

Run order (from the repository root, Python 3.10+, NumPy, SciPy, pandas):

```
python analysis/run_review_m07_benchmark.py     # ~3 min on 2 cores
python analysis/run_review_m07_calibration.py   # ~3 min
python analysis/run_review_sensitivity.py       # ~35 min
python analysis/run_review_reliability.py       # ~4 min (needs the calibration outputs)
python analysis/run_review_real_scans.py        # ~20 min (needs data/afm_richard/raw)
python figure_scripts/review/figure_review_m07_baselines.py   # and the three other figure scripts
```

`SPM_WORKERS` sets the number of processes (default 2). The benchmark script
re-verifies all 60 crash-benchmark surfaces against
`results/synthetic/case_manifest.csv` before running.

Known limitation found here: constant (saturated) lines are not reliably
flagged by either detector, because its statistics respond to excess, not
missing, within-line variation (`real_injection.csv`, kind = saturation).
`run_review_real_scans.py` needs the raw AFM measurements, which are not in
the public copy (`DATA_AVAILABILITY.md`); its outputs in `results/review/real_*.csv`
are public. All other review scripts run from the public copy.
