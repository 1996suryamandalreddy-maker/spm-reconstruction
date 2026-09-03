# Model scope and permitted interpretation

## Primary model

M07 `(S2, CT, G0, P1)` is the primary experimental interpretation model. It contains a height/rate state, a linewise confidence detector, no lateral post-update regularization, one acquisition direction, and RTS smoothing.

## Controlled exploratory components

- **S6:** height-only observations directly identify only a three-state slow-axis core. S6 is retained as an observability-limited ablation.
- **GC:** the edge-aware lateral operation modifies the point estimate after the Kalman update without a fully propagated smoother covariance. It is not a complete Gaussian-process posterior.
- **P2:** the implementation combines passes by a quality-weighted mean, assigns `q=max(qf,qb)`, and begins with `R/2`. It is not exact information-form fusion when qualities differ and is detrimental on average in the reported factorial benchmark.
- **Adaptive R:** innovation-covariance matching is gated after burn-in and is nearly flat on the analyzed real datasets.

## Uncertainty

Raw `sqrt(P)` is useful for ranking error and visualizing information loss, but clipping, heuristic quality, model mismatch, and optional post-processing prevent an unqualified Gaussian-posterior coverage claim. Quantitative intervals in the manuscript are empirical intervals calibrated on 54 cases and evaluated on 54 disjoint held-out cases.

## Experimental references

- Opposite-pass data provide consistency, not clean accuracy.
- STM reciprocal-space peaks test preservation of crystalline periodicity.
- AFM gratings test dimensional preservation and expose detector scale sensitivity.

## Out-of-scope physics

Finite-tip convolution, lateral coordinate jitter, piezo hysteresis, creep, and detailed feedback dynamics require additional observation or coordinate models. The distributed implementation should not be represented as correcting those mechanisms universally.

