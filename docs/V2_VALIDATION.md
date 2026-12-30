# V2 validation report

## Measured field evidence

The expanded field study completed 5,103 model-condition evaluations:
3 datasets × 3 temporal test blocks × (1 clean + 4 perturbation families ×
2 levels × 10 paired repetitions) × 7 models.
Across all source grids there are 72,343 expected time slots and 71,253
recorded values; 1,090 missing values are left blank. Each experiment
uses its own training, width-validation, calibration and test blocks.

At **40% Gaussian noise** (test-block average RMSE, in the dataset's units):

| Dataset | Clean T1 | Robust T1 | Gated IT2 | GT2 alpha | Robust AR |
|---|---:|---:|---:|---:|---:|
| Appliance energy (Wh) | 79.118 | 67.808 | 67.794 | 67.797 | 68.400 |
| Beijing PM2.5 (µg/m³) | 41.022 | 31.526 | 31.689 | 31.476 | 33.581 |
| Bike rentals (count/hour) | 157.402 | 136.431 | 134.542 | 135.558 | 127.567 |

Robust training versus clean Type-1 improves mean RMSE by 14.295%, 23.148%,
and 13.323%, respectively. This is the augmentation effect, **not an
effect attributable to Type-2 membership**. Compared to the equally trained
robust Type-1 baseline, the gated Type-2 changes are +0.020%, −0.518%,
and +1.385% (positive is improvement); the GT2 changes are +0.016%,
+0.158%, and +0.640%. In the energy and PM2.5 comparisons, the Type-2
increment is marginal; robust linear AR dominates the fuzzy variants
for bike rental data at this noise level. This supports qualified rather
than universal claims.

At 40% Gaussian noise, empirical calibrated coverage for gated IT2 is
88.0%, 84.8%, and 88.2%, respectively. Those results are not guaranteed
90% coverage; dependent samples and distribution shift violate the
exchangeability conditions. Results for all four perturbation types and
the clean case, including negative findings and interval-score tradeoffs,
are available in `results/v2/summary.csv` and `paired.csv`. The latter
includes wins over identical perturbations and fold-specific means/ranges.

![Measured paired model ablation](assets/field-ablation.png)

## GT2 convergence and exact endpoint verification

The convex secondary firing membership family gives exact continuous
alpha-cut endpoints (floating-point arithmetic). The centroid quadrature
is approximate. Over 500 seeded 16-rule synthetic cases, compared
with a 257-plane numerical reference:

| α planes | Mean absolute centroid difference | Maximum difference |
|---:|---:|---:|
| 9 | 4.442e−4 | 2.366e−3 |
| 17 | 1.110e−4 | 6.776e−4 |
| 33 | 2.740e−5 | 1.378e−4 |
| 65 | 6.529e−6 | 3.712e−5 |
| 129 | 1.313e−6 | 8.763e−6 |

Maximum observed nesting violation: 0. The independent small-rule exhaustive
grid matches the alpha-cut endpoints to within 1e−12 in the unit test.
The 257-plane method is a numerical reference, not a proof of exact centroid
integration.

## Conditional control validation

For the specific projected scalar plant with b=0.16, maximum gain 1.2,
bounded noise 0.1 and disturbance 0.02, the contraction coefficient is
ρ=0.84 and the bounded constant-reference radius is 0.245. The full
inequality includes reference changes. With 25 seeds × 2 control variants
× 180 steps, all 9,000 simulated steps respected the derived envelope,
and the maximum numerical violation was 0. The proof, not the sample
simulation, establishes the conditional certificate.

![Numerical convergence and certified tracking](assets/gt2-control.png)

## Software and interface

- 38 unit, numerical-oracle, data integrity, temporal protocol, control
  certificate and API tests passed locally.
- JavaScript syntax checked; previous interface tests passed on GitHub in V1.
- V2 desktop and mobile end-to-end checks exercise all eight workspaces,
  live α-plane inference, bounded control, field evidence filtering, CSV
  export and responsive overflow. Local Chromium was unavailable
  (system wrapper pointed to a missing executable, Playwright download HTTP 403).
  The V2 browser job passed on [GitHub Actions run 52743076956](https://github.com/mahmmooudian/type2-uncertainty-lab/actions/runs/52743076956), including desktop/mobile checks and screenshot capture. Subsequent CI runs verify later refinements.
- Local reports are in `results/v2/`; exact CI status is shown by the
  repository's CI badge and Actions run.

No peer review, external user study, multivariate feature learning, online
production deployment, unrestricted GT2 model or physical plant certification
is asserted. Exact model accuracy depends on the specified domain and
disturbance model.
