# Validation report

Local environment: Python 3.12.16, NumPy 2.3.5, Linux CPU.

## Software verification

- 25 unit, numerical-oracle, protocol and API tests passed (including 350 randomized scalar reducer cases, randomized vertex enumeration, 300 batch-to-EKM comparisons, tiny weights, and tied consequents).
- JavaScript syntax checked with Node.
- OpenAPI and HTML asset routes exercised with FastAPI TestClient.
- Full desktop/mobile UI smoke test supplied in tests/ui_smoke.py and configured in CI. It could not run here: local Chromium executable was missing and Playwright browser download returned HTTP 403. No visual or cross-platform UI outcome is claimed yet.

## Completed experiments

All three main scenarios completed at 30 paired repeats each. Each scenario independently selects on validation and evaluates a held-out test block. These are scenario-specific calibrations, not a train-on-Gaussian/test-on-drift domain shift benchmark.

| Scenario | 40% noise T1 RMSE | Known-noise tuned IT2 | Causal adaptive IT2 | Tuned change | Adaptive change |
|---|---:|---:|---:|---:|---:|
| reference | 0.080694 | 0.080246 | 0.080257 | 0.555% | 0.542% |
| uniform | 0.080495 | 0.080040 | 0.080085 | 0.565% | 0.509% |
| drift | 0.038756 | 0.038749 | 0.038766 | 0.016% | -0.028% |

## Type-reduction benchmark

| Rules | KM ms | EKM ms | KM/EKM | Max abs endpoint agreement | Oracle error |
|---:|---:|---:|---:|---:|---:|
| 9 | 52.66 | 27.77 | 1.90× | 3.33e-16 | 1.11e-16 |
| 27 | 31.97 | 26.12 | 1.22× | 4.44e-16 | 5.55e-17 |
| 81 | 37.97 | 32.01 | 1.19× | 1.67e-16 | 1.11e-16 |
| 243 | 55.62 | 48.50 | 1.15× | 1.11e-16 | 1.11e-16 |

These timings include Python-level validation and sorting and are machine-dependent. EKM speedup is measured, not assumed. Exact oracle comparisons use a subsample per rule count.

## Interpretation

At 40% Gaussian noise, the known-noise width selection and causal adaptive method both produce small improvements. At 40% drift the adaptive method is slightly worse than T1, demonstrating no general superiority. The controlled experiment is synthetic and extrapolation requires a new sensor dataset. The original source code was not available, so exact parity cannot be claimed.

The full measured artifacts are in results/reference, results/uniform, results/drift and results/extensions.
