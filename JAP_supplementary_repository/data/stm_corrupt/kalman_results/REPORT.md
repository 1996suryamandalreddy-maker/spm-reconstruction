# Kalman reconstruction check on real corrupt STM images

## Experiment

All six real `.npy` images were loaded as finite two-dimensional forward scans
and processed with every compatible single-pass (`P1`) Kalman model:

- M01 `(S2, C0, G0, P1)`
- M07 `(S2, CT, G0, P1)`
- M09 `(S2, CT, GC, P1)`
- M19 `(S6, C0, G0, P1)`
- M25 `(S6, CT, G0, P1)`
- M27 `(S6, CT, GC, P1)`

The six `P2` models were not run because these files do not contain the
backward/retrace scan they require.

All 36 applicable runs completed with the correct output shape, finite values,
and no clipping at the implementation's `[-0.3, 1.4]` physical bounds.

## Result

The code is operational on these real images. The reconstructions visibly
reduce scan-line noise and severe streak amplitudes, and the `CT` classifier
flags many visibly damaged lines. However, the default models also smooth fine
texture and do not completely remove the strongest horizontal artifacts.

This is evidence that the filters are functioning, but it is not proof that
they recover the true surface. No clean ground truth or paired retrace is
available, so RMSE, SSIM, and reconstruction accuracy cannot be measured.

### M27 per-image diagnostics

| Image | Input/output correlation | Row-jump ratio | Texture ratio | Mean quality | Quality below 0.5 |
|---|---:|---:|---:|---:|---:|
| AuSi111-1 | 0.989 | 0.366 | 0.624 | 0.944 | 0.000 |
| AuSi111-3 | 0.893 | 0.173 | 0.695 | 0.957 | 0.000 |
| Si100-Ge-1 | 0.984 | 0.522 | 0.810 | 0.964 | 0.027 |
| Si100-Ge-2 | 0.985 | 0.529 | 0.848 | 0.975 | 0.010 |
| Si100-Ge-3 | 0.792 | 0.183 | 0.586 | 0.874 | 0.118 |
| Si111-1 | 0.935 | 0.360 | 0.611 | 0.973 | 0.013 |

`Row-jump ratio` is the reconstructed/input ratio of the 95th-percentile
adjacent-line discontinuity. Lower values show stronger line-artifact
suppression, but may also reflect smoothing. `Texture ratio` is the analogous
ratio of mean horizontal total variation; values below one indicate loss of
fine-scale content.

Across all images, M27 retained mean input/output correlation 0.930, reduced
the row-jump proxy to 0.355 of its input value, and retained 0.696 of the
horizontal texture proxy. M01 produced similar aggregate behavior and is a
useful simpler baseline.

## Important observations

- `Si100-Ge-3` is the strongest positive diagnostic case: damaged lines in the
  lower portion produce large innovation spikes and low quality scores, and
  their streak amplitudes are reduced. Some streaks remain.
- `AuSi111-3` and `Si111-1` show strong visual smoothing. Atomic or fine scan
  texture may be removed together with noise.
- The unguided classifier variants M07 and M25 alter `Si100-Ge-3` especially
  strongly (input/output correlations near 0.58). The GP variants M09 and M27
  are safer on this image (correlations near 0.79).
- The default parameters were developed for the repository's synthetic scale.
  Real-data validation should include expert review and preferably a clean or
  repeated/retrace reference before selecting a model for scientific use.

## Files

- `summary.csv`: complete diagnostics for all 36 runs
- `*_comparison.png`: input beside all six reconstructions
- `*_M27_diagnostics.png`: M27 input, output, difference, quality,
  uncertainty, and line-monitoring plots
- `*.npz`: reconstructed image and Kalman diagnostic arrays for each run

Re-run from the repository root with:

```powershell
.\.venv\Scripts\python.exe run_real_kalman.py
```
