# Engineering notes

## Design decisions
- NumPy-only numerical core; avoids GPU or special fuzzy libraries.
- FastAPI serves the static UI and JSON, with explicit pydantic bounds. API targets localhost. No database or telemetry.
- Pure functions where practical; deterministic seeded experiments with training-only scaling.
- Vectorized exact enumeration for high-volume width sweep; separately validated scalar KM/EKM algorithms. Timing measured separately, not conflated with preprocessing.
- QR-augmented ridge avoids squaring the condition number through normal equations in the main study.
- Input validations for finite values, shape, fuzzy membership order, permitted noise/width ranges, and bounded CSV sizes.
- Dataset and benchmark outputs are local, synthetic by default. User CSVs are in memory and never included in the repository by the app.

## Operational limitations
This is a research workbench, not a public multi-tenant web service. Public deployment would require authentication, request-body limits, rate limiting, worker isolation and job cancellation. CSV accepts only ordered one-column finite observations; no missing-data interpolation, timestamps, irregular sampling, or automatic drift detection are asserted. The optional z-slice model has a declared approximation and must not be interpreted as exact GT2 inference. Do not use the demonstration controller on actual equipment without separate formal and safety validation.

## Scientific risk register
| Risk | Mitigation |
|---|---|
| Data leakage | Split before lag features; train-only normalizer; independent validation and test RNG |
| Underflow and zero mass | Log firing bounds, normalized weights, explicit rejection of all-zero bounds |
| Floating-point switch ties | Detect switch cycles and recompute by exact enumeration |
| Oracle-biased validation | Label tuned width as known-noise comparator; add causal adaptive baseline |
| Claim inflation | Publish full metrics including cases with no improvement |
| Statistical dependence | Bootstrap paired run-level differences, acknowledge fixed-series limitation |
| Unseen real-world data | User CSV support, explicit external validation requirement |

## Reproducibility
Use the recorded seed and declared parameters. Numerical differences across NumPy/BLAS and OS may be small. Wall-clock time can vary materially; run benchmarks on the target machine before making performance claims.
