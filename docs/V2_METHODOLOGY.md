# Version 2: field evidence, convex GT2 inference, and certified scalar tracking

## Scope and predeclared research questions

Version 0.1.0 is retained as the independent Mackey–Glass replication. Version
0.2.0 adds three empirical research tracks:

1. Does training-time noise augmentation improve a forecasting model on noisy
   recorded series? Does interval Type-2 inference add anything beyond that same
   robustly fitted Type-1 model?
2. Can a causal footprint gate select width without knowing the test disturbance
   type or magnitude, and can a general Type-2 secondary membership model yield
   an inspectable output fuzzy set?
3. Can the bounded scalar control example support a mathematical contraction
   argument under explicitly declared assumptions?

This is engineering and empirical evidence, not a proof of universal superiority.
The first two field series were used for a pilot run of the already specified
method. The main expanded run uses the same model family and perturbation
protocol with additional repetitions and alpha resolution; the third bike
dataset is an additional prospective domain. No test outcomes drive width
or coefficient selection within a fold.

## Real datasets and data governance

- Candanedo (2017), [Appliances Energy Prediction](https://doi.org/10.24432/C5VC8G),
  measured energy usage (Wh), every ten minutes; 19,735 readings.
- Chen (2017), [Beijing Multi-Site Air Quality](https://doi.org/10.24432/C5RK5G),
  hourly recorded PM2.5 at the fixed Aotizhongxin site; 35,064 expected readings.
  The station is alphabetically first, not chosen for performance.
- Fanaee-T (2013), [Bike Sharing](https://doi.org/10.24432/C5W894),
  hourly recorded rental counts; 17,544 expected hours, including explicitly
  marked absent hours. Perturbed counts model *hypothetical* measurement errors,
  not verified errors in the historical rental logs.

All three datasets are CC BY 4.0 as designated by UCI. Only the derived timestamp
and scalar value columns are distributed in `data/`; original archives are
not bundled. The manifest contains archive and derived SHA-256, provenance,
unit, cadence, endpoints and missing counts. The loader preserves time order,
verifies the expected uniform grid, rejects duplicate times and never fills
a missing target. A forecast window is included only when the trailing
19 consecutive observed readings and its next recorded target are finite.
The targets are original readings, not an independently measured latent truth.

## Chronological protocol

For each dataset, use expanding train fractions ending at 50%, 60%, 70%.
Each training block is followed by 10% validation, 10% calibration and a
10% test block. The test blocks are non-overlapping, and no lag crosses the
boundary between partitions. A later fold may train on earlier timestamps;
this is a rolling-origin evaluation, not three IID samples.
The immutable recorded series is perturbed only at input time; clean
recorded next-step readings remain the target. Each test condition has 10
paired noise realizations, except the deterministic clean run.
Four scenarios at 20% and 40% of the recorded training-series standard deviation:
Gaussian noise, equal-variance uniform noise, linear sensor drift plus small
Gaussian noise, and sparse impulsive corruption. Drift/impulse are entirely
excluded from training, selection, and calibration. The Gaussian/uniform
scales are comparable; the drift/impulse amplitudes are defined by their
explicit formulas, not equal marginal variance.

## Model family and ablations

The four lagged scalar features are at offsets 0, 1, 6, 18. This is a separate
field protocol; it does not replace the original Mackey–Glass lag selection.
All feature normalization and 80 first-order TSK coefficients are fitted on
training rows via ridge-augmented QR (ridge = 0.01). Train a clean model and a
robust model: the latter uses the clean training windows plus Gaussian and
uniform corruption at 10% and 30% (all targets unchanged). The robust Type-1
and the three fuzzy uncertainty variants share the identical robust model.

| Comparator | Purpose |
|---|---|
| Persistence | Operational naive comparator |
| Robust-AR | Linear least-squares baseline on identical augmented inputs |
| T1-clean | Isolates augmentation |
| T1-robust | Strong matched Type-1 ablation |
| IT2-fixed | One width selected by mean validation squared error |
| IT2-gated | Causal matrix of widths selected by conditional squared error |
| GT2-alpha | Convex triangular secondary firing model using the fixed validation width |

The gate uses two dimensioned features: median absolute second difference of
the trailing 19 samples and absolute deviation of the last reading from that
window's median. Each feature is divided into three validation quantile bins.
For a cell, choose width in {0, 0.05, 0.1, 0.2, 0.4} by
`(sum_cell_loss + 100 * global_mean_loss)/(cell_count + 100)`.
This fixed shrinkage reduces overfitting in sparsely populated regimes.
The lookup table is learned once per fold from validation only. Neither actual
noise labels nor future observations nor test targets enter its prediction rule.
The algorithm is a research contribution of this implementation, not a claim
of priority in the literature.

## General Type-2: secondary firing grades and alpha-planes

For each rule, construct a triangular secondary membership over firing
strength w with support [l,u], peak m (nominal firing). At secondary level
α in [0,1], the admissible continuous weights lie in
[l+α(m−l), u−α(u−m)]. Assume independent rule firing strengths
and combine secondary grades by the minimum t-norm. The extension principle
thus makes the constrained output alpha-cut the image of the product of those
intervals under the weighted-average function. That image is an interval
because the feasible positive-mass domain is connected and the weighted
average is continuous there. Its endpoints are solved by exact switch
enumeration, and its cuts are nested as α increases.

For the resulting type-1 output membership μ(c), the layer-cake identity gives
its centroid, using the left and right endpoints L(α), R(α):

```text
area = integral_0^1 (R(α) - L(α)) dα
moment = integral_0^1 (R(α) - L(α)) * (R(α) + L(α))/2 dα
centroid = moment / area
```

Zero-area outputs collapse to their core singleton. The numerical method
integrates the alpha cuts with the trapezoidal rule (17 planes in the field
benchmark; the explorer allows up to 129). Endpoints are exact for the
declared convex secondary continuous model, modulo floating-point arithmetic;
the defuzzification integral is approximated. An exhaustive small embedded
grid oracle independently checks endpoints, and convergence, symmetry,
nested cuts, and Type-1 collapse are tested. This is a well-defined GT2 family,
not an implementation of arbitrary non-convex or dependent secondary
memberships. The legacy z-slice sandbox remains labeled an approximation.

Source: Mendel et al. (2009), [α-Plane Representation for Type-2 Fuzzy Sets:
Theory and Applications](https://sipi.usc.edu/~mendel/publications/Mendeletalalpha-planeTFS10-09.pdf).
The layer-cake centroid is an elementary integration identity; it is not the
same as averaging endpoint estimates with alpha weights.

## Calibration and uncertainty evaluation

Fuzzy endpoint coverage measures whether the recorded target lies in the fuzzy
support; it is not a probability. On a distinct calibration block, compute
nonconformity s = max(L−y, y−R, 0). For each model independently, take the
finite-sample corrected empirical 90th percentile at rank ceil((n+1)*0.9),
capped at n, and expand both sides by this value. This follows the
split-conformal construction, but the exchangeability assumptions for its
distribution-free guarantee do not hold for overlapping time-series windows
and synthetic distribution shift. Report empirical coverage and mean width
on the test blocks, plus interval score

```text
S_0.1 = (U−L) + 20*max(L−y,0) + 20*max(y−U,0)
```

with no nominal coverage guarantee. For point scores, RMSE and MAE are
reported in each dataset's own units. Aggregate equally across paired
repetitions and separate temporal folds. Do not compare raw RMSE between
datasets with incompatible units. The paired comparison reports fold-level
means and their range, avoiding false IID confidence statements across
dependent, overlapping records.

## Scalar control certificate

Let the reference r_k and state x_k lie in [0,1] and let the plant be

```text
x[k+1] = P((1−b)x[k] + b u[k] + d[k]),  0 < b < 1
u[k]   = P(r[k] + K[k] (r[k]−x[k]−n[k]))
P      = projection onto [0,1]
0 <= K[k] <= Kmax
```

The fuzzy gain is the midpoint of the type-reduced interval over singleton
gains in [0.15 Kmax,Kmax], hence is within that sector.
For a fixed realized K, compare the command with and without measurement
noise. Projection is 1-Lipschitz, so the difference is bounded by Kmax |n|.
The command without noise lies along the saturated line from r toward
r+K e, where e=r−x. By projection geometry it can be written
r+κ e with 0<=κ<=K. Since r is a fixed point of projection:

```text
|e[k+1]| <= ρ |e[k]| + b Kmax |n[k]| + |d[k]| + |r[k+1]−r[k]|
ρ = max(|1−b|, |1−b−b Kmax|)
```

A gain-independent certificate exists if ρ<1.
With constant r and zero disturbance/noise, V(e)=e² gives
V(e[k+1])−V(e[k]) <= −(1−ρ²)e[k]²: global exponential stability
on the stated projected scalar domain. For constant reference and bounded
inputs q=b Kmax N+D, the inductive bound is
|e[k]| <= ρ^k|e[0]|+q(1−ρ^k)/(1−ρ). With reference shifts, the code adds
their absolute increment per step. The simulator rejects noncontractive
parameters and compares every sample with the analytic envelope. This is
not a stability guarantee for arbitrary plants, uncertain plant coefficients,
unbounded noise or the separate v1 illustrative controller.

## Reproduction

```bash
python -m fuzzy_lab.prepare_data --archives ./downloads --out data
python -m fuzzy_lab.field_study --data data --out results/v2 --repeats 10 --planes 17 --package-evidence fuzzy_lab/static/v2-results.json
python -m fuzzy_lab.verify_v2
python -m unittest discover -s tests -v
python tests/ui_smoke.py
```

The field CLI uses the bundled, checksum-verified data offline; the first command
is optional and downloads the official archives. See `results/v2/field.json`,
the CSV tables and the packaged dashboard evidence.
