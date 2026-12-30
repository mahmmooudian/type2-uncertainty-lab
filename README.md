# Type² Uncertainty Lab

**Interval type-2 fuzzy inference, sensor uncertainty, and reproducible time-series forecasting**

A local-first research engineering workbench based on Amir Mohammad Mahmoudian's MSc seminar *Application of Type-2 Fuzzy Sets in Modeling and Managing Uncertainty*. This independent implementation goes beyond the original 33-slide study by evaluating the untouched chronological test partition, implementing a causal adaptive footprint, and exposing an interactive research application.

> Research prototype, not an operational control system. Performance is measured, not promised. Fuzzy output bounds are not statistical confidence intervals.

## Highlights

- **Primary study:** Mackey–Glass delay equation, 6,000 time points, 1,000 burn-in, 2,981 / 981 / 981 non-crossing windows; 16 first-order TSK rules, 80 coefficients, ridge-augmented QR.
- **Type reduction:** discrete exact switch enumeration, KM, EKM; randomized oracle, vertex, tie, zero-mass and tiny-weight tests.
- **Generalization:** choose FOU center half-width from validation only, then evaluate withheld test data with separate seeded disturbances. Six noise levels, eleven widths, 30 paired noisy repetitions.
- **Adaptive IT2:** a validation-calibrated trailing roughness estimator selects the footprint using past sensor readings only; no test noise labels.
- **Extensions:** alternate noise distributions, user-provided chronological series, GT2 z-slice approximation and synthetic first-order control sandbox.
- **Professional web UI:** responsive six-workspace research dashboard, live computation, visual FOU and rules, RMSE, coverage, width, tracking plots, CSV/JSON export, API documentation.
- **Engineering:** CPU-only Python package, FastAPI interface, reproducibility CLI, test suite, GitHub Actions workflow.

## Quick start (Windows / Linux / macOS)

Python 3.10+ recommended. No GPU, account, API key, or external data service is required.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -e ".[test]"
python -m uvicorn fuzzy_lab.api:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000** for the workbench, or **http://127.0.0.1:8000/docs** for OpenAPI. Bind only to localhost; this is a single-user research app, not an authenticated public service.

## Architecture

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

## Reproduce the experiments

```bash
# Full primary study; all data generated locally
python -m fuzzy_lab.reproduce --out results/reference --repeats 30
# Stress studies with alternative disturbances
python -m fuzzy_lab.reproduce --out results/uniform --scenario uniform --repeats 30
python -m fuzzy_lab.reproduce --out results/drift --scenario drift --repeats 30
# Exploratory regression and control
python -m fuzzy_lab.cli --out results/extensions --repeats 3
# Verification
python -m unittest discover -s tests -v
```

Output includes per-run and aggregate metrics, validation width selections, adaptive calibration, paired bootstrap confidence intervals for RMSE differences, reducer timing and numerical agreement, and example time traces. Timing will vary by hardware.

## Measured results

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

## Scientific boundaries

A Gaussian membership uncertainty band models uncertainty in membership parameters, not a probability distribution of outcomes. Width tuning using the known noise level is an oracle comparator; only the adaptive method avoids that label, and its causal proxy still requires validation on new real sensors. GT2 z-slices are an exploratory nested-band approximation, not an exact general type-2 implementation. The controller assumes a dimensionless first-order plant and is not stability-certified.

See [methodology](docs/METHODOLOGY.md), [engineering notes](docs/ENGINEERING.md), [validation report](docs/VALIDATION.md), and [API](docs/API.md).

## References

1. Karnik & Mendel (2001), *Centroid of a type-2 fuzzy set*, [DOI](https://doi.org/10.1016/S0020-0255(01)00069-X).
2. Wu & Mendel (2009), *Enhanced Karnik–Mendel Algorithms*, [DOI](https://doi.org/10.1109/TFUZZ.2008.924329).
3. Mendel & John (2002), *Type-2 Fuzzy Sets Made Simple*, [DOI](https://doi.org/10.1109/91.995115).
4. Liang & Mendel (2000), *Interval Type-2 Fuzzy Logic Systems: Theory and Design*, [DOI](https://doi.org/10.1109/91.873577).

Author / research context: **Amir Mohammad Mahmoudian** · Computer Science, Systems Theory. This repository's implementation was developed with AI assistance; review and validate before academic submission or production use.
