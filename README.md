<div align="center">

# Type² Uncertainty Lab

### Interval Type-2 Fuzzy Inference & Adaptive Uncertainty Management

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Type-2](https://img.shields.io/badge/Interval_Type--2_Fuzzy_Logic-6D28D9?style=for-the-badge)
[![CI](https://github.com/mahmmooudian/type2-uncertainty-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/mahmmooudian/type2-uncertainty-lab/actions)
![Version](https://img.shields.io/badge/Version-0.2.0-blue)
![Tests](https://img.shields.io/badge/Verified_Unit_Tests-38%2F38-success)
![Status](https://img.shields.io/badge/Status-Engineering_Research_Platform-blue)

**Uncertainty Modeling | Fuzzy Systems | Adaptive FOU |
Time-Series Forecasting | Numerical Optimization**

A CPU-first, inspectable research platform for uncertainty-aware fuzzy
inference, causal adaptation, and reproducible experimental evaluation.

[Architecture](#high-level-architecture) ·
[Methodology](#technical-methodology) ·
[Results](#verified-validation-results) ·
[V2 Field Study](#version-02-field-validation) ·
[Interface](#research-interface) ·
[Documentation](#engineering-documentation) ·
[Installation](#quick-start)

</div>

---

## Executive Summary

Type² Uncertainty Lab is a local-first research engineering workbench based on Amir Mohammad Mahmoudian's MSc seminar *Application of Type-2 Fuzzy Sets in Modeling and Managing Uncertainty*. This independent implementation goes beyond the original 33-slide study by evaluating the untouched chronological test partition, implementing a causal adaptive footprint, and exposing an interactive research application.

> Research prototype, not an operational control system. Performance is measured, not promised. Fuzzy output bounds are not statistical confidence intervals.

---

## Version 0.2: Field Validation

Version 0.2 expands the original chronological Mackey–Glass study into a
real-data, matched-baseline experimental framework. It adds convex General
Type-2 alpha-plane reduction, a causal two-feature FOU gate, independent
interval calibration, and a conditional Lyapunov/contraction certificate.

| Research Component | V2 Scope |
|---|---:|
| Recorded datasets | 3 |
| Recorded observations | 71,253 |
| Non-overlapping temporal test blocks | 9 |
| Model-condition evaluations | 5,103 |
| Matched comparators | 7 |
| Paired repetitions per noisy condition | 10 |
| Alpha-plane convergence cases | 500 |
| Certified scalar simulations | 9,000 steps |
| Local automated Python tests | 38 |

### Real data — 40% Gaussian measurement perturbation

| Dataset | T1 clean | T1 robust | IT2 gated | GT2 alpha | Robust linear AR |
|---|---:|---:|---:|---:|---:|
| Appliance energy (Wh) | 79.118 | 67.808 | 67.794 | 67.797 | 68.400 |
| Beijing PM2.5 (µg/m³) | 41.022 | 31.526 | 31.689 | 31.476 | 33.581 |
| Bike rentals (count/hour) | 157.402 | 136.431 | 134.542 | 135.558 | 127.567 |

Robust training improves RMSE by 14.30%, 23.15%, and 13.32% versus
clean Type-1. The incremental benefit of fuzzy Type-2 is smaller: gated IT2
changes RMSE by +0.02%, −0.52%, and +1.38% relative to matched robust
Type-1 (positive is improvement). GT2 is similarly modest.
A robust linear comparator performs best for bike rentals.
This distinction prevents attribution of the noise-augmentation effect
to the fuzzy inference mechanism itself.

![Measured field-data robustness and ablation](docs/assets/field-ablation.png)

### Numerical and theoretical evidence

![GT2 alpha resolution and conditional stability](docs/assets/gt2-control.png)

For 500 random 16-rule cases, the mean centroid difference relative to a
257-plane numerical reference falls from 4.44×10⁻⁴ at nine alpha planes to
2.74×10⁻⁵ at 33 and 1.31×10⁻⁶ at 129. Endpoints are exact for the declared
independent convex secondary firing membership model; the integral is
numerical. For the normalized scalar control plant, the derived contraction
coefficient is ρ=0.84 and the bounded-input envelope is respected in
9,000 simulated steps. The certificate is conditional on the specified plant.

Read [V2 methodology](docs/V2_METHODOLOGY.md), [measured V2 validation](docs/V2_VALIDATION.md),
[dataset provenance](data/README.md) and [V2 API](docs/V2_API.md).

---

## Engineering Problem

| Challenge | Architectural Response |
|---|---|
| Uncertain antecedent membership | Exact Gaussian mean-uncertainty envelopes |
| Computationally expensive type reduction | Discrete switch enumeration, KM and EKM |
| Time-series leakage | Chronological windows isolated by partition |
| Unknown sensor noise | Causal roughness-based adaptation calibrated on validation |
| Unverifiable model comparisons | Paired seeded trials, held-out evaluation and downloadable artifacts |

---

## High-Level Architecture

```mermaid
flowchart TD
    G[Mackey-Glass / sensor CSV] --> S[Chronological split and lag windows]
    S --> T[Clean training only]
    T --> Q[Standardization + ridge QR / first-order TSK]
    S --> V[Validation-only noise and FOU sweep]
    Q --> V
    V --> F[Frozen width table + causal calibration]
    S --> H[Held-out test with independent noise]
    F --> H
    Q --> H
    H --> R[Exact interval solver / KM / EKM]
    R --> M[Paired RMSE MAE coverage width and bootstrap CI]
    M --> A[FastAPI + web UI / CLI / CSV JSON]
```

Core components:

| Module | Responsibility |
|---|---|
| `fuzzy_lab/timeseries.py` | DDE simulation, windows, chronological protocol, 80-coefficient linear TSK, batch exact reducer, adaptive width |
| `fuzzy_lab/reduction.py` | Validated scalar centroid/center-of-sets reference, KM, EKM |
| `fuzzy_lab/model.py` | Gaussian parameter envelopes, zero-order regression, exploratory z-slice aggregation |
| `fuzzy_lab/experiments.py` | General regression, reducer benchmark, bounded controller |
| `fuzzy_lab/api.py` | Validated local JSON endpoints and static web dashboard |
| `fuzzy_lab/reproduce.py` | Research replication CLI and raw/aggregate artifacts |
| `fuzzy_lab/static/` | Responsive local interface, SVG plots, exports |
| `tests/` | Unit, numerical-oracle, protocol and API tests |

---

## System Characteristics

- **Primary study:** Mackey–Glass delay equation, 6,000 time points, 1,000 burn-in, 2,981 / 981 / 981 non-crossing windows; 16 first-order TSK rules, 80 coefficients, ridge-augmented QR.
- **Type reduction:** discrete exact switch enumeration, KM, EKM; randomized oracle, vertex, tie, zero-mass and tiny-weight tests.
- **Generalization:** choose FOU center half-width from validation only, then evaluate withheld test data with separate seeded disturbances. Six noise levels, eleven widths, 30 paired noisy repetitions.
- **Adaptive IT2:** a validation-calibrated trailing roughness estimator selects the footprint using past sensor readings only; no test noise labels.
- **Extensions:** alternate noise distributions, user-provided chronological series, GT2 z-slice approximation and synthetic first-order control sandbox.
- **Professional web UI:** responsive six-workspace research dashboard, live computation, visual FOU and rules, RMSE, coverage, width, tracking plots, CSV/JSON export, API documentation.
- **Engineering:** CPU-only Python package, FastAPI interface, reproducibility CLI, test suite, GitHub Actions workflow.

---

## Technical Methodology

### 1. Mackey–Glass Data Generation
The primary experiment integrates a delayed differential equation with RK4,
step size 0.1 and delay 17. Four lagged readings predict the next clean target.
All normalization statistics are fitted on training data only.

### 2. First-Order TSK Model
Each of four input features has two Gaussian antecedents, giving
$2^4=16$ rules. Each rule has a bias and four linear coefficients;
a ridge-augmented QR solve estimates 80 coefficients jointly.

### 3. Footprint of Uncertainty
For distance $d=|z-c|$, positive scale $\sigma$, and center uncertainty $\delta$:

$$\overline{\mu}(z)=\exp\left(-\frac{\max(d-\delta,0)^2}{2\sigma^2}\right),\qquad
\underline{\mu}(z)=\exp\left(-\frac{(d+\delta)^2}{2\sigma^2}\right).$$

Rule firing intervals are combined via products, with log-space
scaling for numerical stability.

### 4. Type Reduction
The exact reducer enumerates monotonic switches in sorted consequent
values. Karnik–Mendel (KM) and Enhanced KM (EKM) iteratively locate
the endpoint switches. The output midpoint is a point estimate;
interval endpoints characterize fuzzy uncertainty.

### 5. Adaptive FOU and Evaluation
Eleven widths are evaluated on validation data. The causal adaptive
strategy uses the median absolute second difference over a trailing
19-point window and a validation-calibrated lookup. Frozen models
are evaluated on independent test perturbations.
See [methodology](docs/METHODOLOGY.md) for the complete protocol.

---

## Verified Validation Results

The included `results/reference/` artifacts are from the actual current implementation, not values copied from the original slides. The original source code and exact configuration were not supplied; exact numerical parity with the original slide results is not claimed.

| Noise | T1 RMSE | IT2 fixed | IT2 selected | IT2 adaptive | Selected width |
|---:|---:|---:|---:|---:|---:|
| 0% | 0.000889 | 0.002711 | 0.000889 | 0.000889 | 0.000 |
| 5% | 0.009944 | 0.010242 | 0.009944 | 0.009944 | 0.000 |
| 10% | 0.020000 | 0.020114 | 0.019998 | 0.020012 | 0.025 |
| 20% | 0.039736 | 0.039682 | 0.039682 | 0.039709 | 0.100 |
| 30% | 0.060415 | 0.060269 | 0.060269 | 0.060262 | 0.150 |
| 40% | 0.080694 | 0.080416 | 0.080246 | 0.080257 | 0.150 |


The full reference run uses 151 paired noise conditions, 1,661 validation-width runs and 906 held-out model runs. Improvement is modest, and some noise conditions favor Type-1 or show no material difference. Do not equate wider intervals with improved prediction. A paired bootstrap estimates variability across noise realizations, conditional on one fixed trajectory; it is not evidence of population-wide generalization.

At 40% noise the adaptive IT2 RMSE changes by 0.542% improvement in the Gaussian
scenario, +0.509% in the uniform scenario, and −0.028% in the drift scenario.
All three scenarios were evaluated with separate validation calibrations.

- **25/25** local Python tests passed.
- Randomized exact-oracle and KM/EKM endpoint comparisons agree to floating-point precision.
- JavaScript syntax and FastAPI asset routes were checked locally.
- Desktop/mobile Playwright tests are configured in CI; the local Chromium download was blocked.
- See [Validation Report](docs/VALIDATION.md) for the measured numerical and runtime details.

---

## Research Interface

The FastAPI application provides eight local responsive workspaces, including a real-data evidence browser with scenario filters, export, matched-model ablations and a live GT2 / stability explorer, alongside
chronological forecasting, Gaussian membership and rule inspection,
type-reduction benchmarking, exploratory regression, synthetic control,
and export of experimental data.

| Layer | Technology |
|---|---|
| Computational engine | Python, NumPy |
| API and validation | FastAPI, Pydantic |
| Presentation | HTML, CSS, JavaScript, SVG |
| Testing | unittest, HTTPX, Playwright |
| Reproducibility | CSV/JSON artifacts, GitHub Actions |

---

### Verified interface preview

The dashboard was exercised on desktop and mobile using Playwright in [GitHub Actions](https://github.com/mahmmooudian/type2-uncertainty-lab/actions/runs/52743076956).
These are actual screenshots from the tested V2 build, not rendered mockups.

[Field evidence workspace](docs/screenshots/field-desktop.png) ·
[GT2 and stability workspace](docs/screenshots/alpha-control-desktop.png) ·
[Mobile field workspace](docs/screenshots/field-mobile.png)

![Field evidence workspace preview](docs/screenshots/field-desktop.png)

## Repository Structure

```text
type2-uncertainty-lab/
├── fuzzy_lab/              # Inference, models, API and web interface
│   ├── gt2.py              # Convex secondary alpha-plane reduction
│   ├── field_study.py      # Robust training, gate, calibration and field evidence
│   ├── certified_control.py # Projected scalar contraction certificate
│   └── static/             # Dashboard assets
├── data/                   # Three attributed UCI series and SHA manifest
├── docs/                   # Technical and scientific documentation
├── tests/                  # Numerical, API and browser tests
├── results/                # Measured data and reproducibility outputs
├── .github/workflows/      # CI workflow
├── pyproject.toml          # Package metadata and dependencies
├── requirements.txt
└── README.md
```

---

## Quick Start

### Clone

```bash
git clone https://github.com/mahmmooudian/type2-uncertainty-lab.git
cd type2-uncertainty-lab
```

Python 3.10+ recommended. No GPU, account, API key, or external data service is required.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -e ".[test]"
python -m uvicorn fuzzy_lab.api:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000** for the workbench, or **http://127.0.0.1:8000/docs** for OpenAPI. Bind only to localhost; this is a single-user research app, not an authenticated public service.

---

## Reproduce the Experiments

```bash
# Full primary study; all data generated locally
python -m fuzzy_lab.reproduce --out results/reference --repeats 30
# Stress studies with alternative disturbances
python -m fuzzy_lab.reproduce --out results/uniform --scenario uniform --repeats 30
python -m fuzzy_lab.reproduce --out results/drift --scenario drift --repeats 30
# Exploratory regression and control
python -m fuzzy_lab.cli --out results/extensions --repeats 3
# V2 real-data study and packaged dashboard evidence
python -m fuzzy_lab.field_study --out results/v2 --repeats 10 --planes 17 --package-evidence fuzzy_lab/static/v2-results.json
python -m fuzzy_lab.verify_v2
# Optional figures: pip install -e ".[plots]"
python -m fuzzy_lab.plots_v2
# Verification
python -m unittest discover -s tests -v
```

Output includes per-run and aggregate metrics, validation width selections, adaptive calibration, paired bootstrap confidence intervals for RMSE differences, reducer timing and numerical agreement, and example time traces. Timing will vary by hardware.

---

## Engineering Trade-offs and Scientific Boundaries

A Gaussian membership uncertainty band models uncertainty in membership parameters, not a probability distribution of outcomes. Width tuning using the known noise level is an oracle comparator; only the adaptive method avoids that label, and its causal proxy still requires validation on new real sensors. The legacy GT2 z-slices are an exploratory approximation; V2 implements a convex independent triangular-secondary alpha-plane model with exact endpoints and numerical defuzzification. The V1 controller remains a sandbox; V2 proves a conditional scalar contraction, not general physical-plant stability. Calibration is empirical under serial dependence and distribution shift.

---

## Engineering Documentation

| Document | Scope |
|---|---|
| [Methodology](docs/METHODOLOGY.md) | Mathematical definitions and traceability |
| [Engineering Notes](docs/ENGINEERING.md) | Architecture and operational constraints |
| [Validation Report](docs/VALIDATION.md) | Recorded experimental and verification outcomes |
| [API Reference](docs/API.md) | Local endpoint contracts |
| [V2 Methodology](docs/V2_METHODOLOGY.md) | Field protocol, alpha-plane derivation and proof |
| [V2 Validation](docs/V2_VALIDATION.md) | 5,103 measured model evaluations and verification |
| [V2 API](docs/V2_API.md) | Field evidence, general Type-2 and certified control |

---

## References

1. Karnik & Mendel (2001), *Centroid of a type-2 fuzzy set*, [DOI](https://doi.org/10.1016/S0020-0255(01)00069-X).
2. Wu & Mendel (2009), *Enhanced Karnik–Mendel Algorithms*, [DOI](https://doi.org/10.1109/TFUZZ.2008.924329).
3. Mendel & John (2002), *Type-2 Fuzzy Sets Made Simple*, [DOI](https://doi.org/10.1109/91.995115).
4. Liang & Mendel (2000), *Interval Type-2 Fuzzy Logic Systems: Theory and Design*, [DOI](https://doi.org/10.1109/91.873577).
5. Mendel et al. (2009), [α-Plane Representation for Type-2 Fuzzy Sets: Theory and Applications](https://sipi.usc.edu/~mendel/publications/Mendeletalalpha-planeTFS10-09.pdf).
6. UCI datasets: [Appliances Energy Prediction](https://doi.org/10.24432/C5VC8G), [Beijing Multi-Site Air Quality](https://doi.org/10.24432/C5RK5G), [Bike Sharing](https://doi.org/10.24432/C5W894).

---

## Author

**Amir Mohammad Mahmoudian** · Computer Science, Systems Theory.

[GitHub](https://github.com/mahmmooudian) · [Portfolio](https://mahmmooudian.github.io/)

This repository's implementation was developed with AI assistance; review and validate before academic submission or production use.
