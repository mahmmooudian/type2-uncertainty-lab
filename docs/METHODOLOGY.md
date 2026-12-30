# Scientific methodology and traceability

Input reference: **Type2_Fuzzy_Research_FA(3).pdf**, 33 slides, supplied by the researcher. It represents the original project stages 1–6, not a fully verified final test study. No backing project files were provided.

| Reference slide | Requirement | Implementation / extension |
|---|---|---|
| 4–5 | Gaussian mean uncertainty, fixed sigma | exact mean-only membership envelope in LinearTSK.bounds |
| 7–9 | Mackey–Glass; RK4 dt 0.1; delayed readings; 3,000/1,000/1,000 splits; paired noise | timeseries.mackey_glass / windows / run_research |
| 10–12 | 16 product rules, 80 coefficients, ridge QR; shared consequents | LinearTSK.fit / prepare / bounds |
| 13–16, 24–25 | Discrete switch enumeration, KM and EKM | reduction.py; exact batch kernel checked independently |
| 17–23 | RMSE, MAE, coverage and width | metrics; per-run and aggregate tables |
| 26–28 | FOU-width sweep | eleven widths selected on validation only |
| 29 | threshold-based decision | interactive threshold sandbox |
| 31–32 | independent held-out evaluation and causal width selection | frozen selection + test stream + adaptive method; paired CIs |
| 33 | sources | README DOI links |

### DDE and windows

The reconstructed Mackey–Glass equation is dx/dt = 0.2 x(t−17)/(1+x(t−17)^10) − 0.1 x(t). Zero prehistory; x(0)=1.2. Fixed-step RK4 with interpolated lagged values; observation every time unit. Parameters beta, gamma, and exponent are conventional defaults; exact original config was unavailable. The generated training standard deviation is recorded in the output, not forced to the earlier slide's 0.2258.

Separate blocks: [1000,4000), [4000,5000), [5000,6000). Each sample uses x(t), x(t−6), x(t−12), x(t−18) to predict clean x(t+1). Noise is added to the observed series before window construction so overlapping windows share measurement errors.

### Model

Fit z = (x−μ_train)/σ_train separately for each feature. Two Gaussian antecedents per feature, centers ±1, fixed σ=1 inferred from the reference example; 16 product rules. Consequent f_i(z)=b_i+a_i·z. Construct a row of normalized membership weights times [1,z] for each rule. Fit all 80 parameters via augmented QR ridge solve (λ=0.0001, explicit independent choice).

For standardized input z and center c, d=|z−c|, mean uncertainty δ:
- upper μ = exp(−max(d−δ,0)^2/(2σ^2))
- lower μ = exp(−(d+δ)^2/(2σ^2))
- combine by product; compute logs and scale by max log upper firing to avoid underflow.

Given rule outputs f_i and independent firing intervals [l_i,u_i], minimize/maximize the weighted average. Sorting outputs makes the extremal weights switch at one threshold; the vectorized exact kernel enumerates every possible switch. KM starts at the average weight, EKM starts at approximated switch indices n/2.4 (left), n/1.7 (right) and updates sums incrementally. For numerical cycles/degenerate mass, a documented exact fallback prevents wrong endpoints. Midpoint delivers point prediction, endpoints give fuzzy interval.

### Validation/test protocol

Train only on clean train windows, do not refit with validation/test.
- noise: 0%, 5%, 10%, 20%, 30%, 40% of training-series standard deviation.
- zero noise: one run; nonzero: 30 independent noise sequences per partition.
- seed 20261219; spawn independent validation/test streams.
- width grid: 0, .025, .05, .075, .10, .15, .20, .25, .30, .40, .50. The exact earlier list and RNG schedule are unavailable; grid is declared before the run.
- select the minimum mean validation RMSE separately per known noise level, ties favor smaller width.
- freeze all coefficients, width table and adaptive calibration before test.
- compare persistence, ordinary least squares, T1, fixed IT2, oracle-noise selected IT2, adaptive IT2 under identical test perturbation.
- adaptive strategy computes median absolute second difference on a trailing 19-point window. Learn monotone roughness prototypes for each noise level from validation; nearest prototype chooses a width. This uses no target or future input, but may misclassify signals whose intrinsic dynamics differ from the calibration data.

The random IID regression sandbox, z-slice approximation and dimensionless control simulation are extensions, separate from the chronological main evidence.

### Statistical interpretation

RMSE and MAE compare point predictions; coverage is empirical fraction of clean values inside the fuzzy interval; width is mean interval size. Paired bootstrap across repetitions estimates a confidence interval of the mean T1–selected-IT2 RMSE difference for the fixed trajectory; it does not treat overlapping observations as independent. Coverage is not a calibrated probability. Noise estimation and robustness to new domains require additional external validation.
