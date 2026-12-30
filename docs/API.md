# Local API

Start `python -m uvicorn fuzzy_lab.api:app --host 127.0.0.1 --port 8000`. Interactive OpenAPI documentation: `/docs`.

| Endpoint | Method | Purpose |
|---|---|---|
| /health | GET | Readiness and version |
| /api/research | POST | Primary chronological experiment, optional single-valued ordered series |
| /api/probe | POST | Gaussian envelopes and rule-level explanation |
| /api/reducers | GET | KM/EKM and exact-oracle local benchmark |
| /api/benchmark | POST | Separate IID regression model comparison |
| /api/control | POST | Synthetic bounded plant |
| / | GET | Six-workspace local web UI |

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/research -H "Content-Type: application/json" -d '{"seed":20261219,"repeats":3,"scenario":"gaussian"}'
```

Return records: validation/validation_runs; test/test_runs; selected_widths; adaptive_calibration/adaptive_diagnostics; paired; examples; metadata with splits and configuration. User input errors return HTTP 422. For a full 30-repeat study, prefer the CLI or explicit UI selector. For custom series provide 600–10,000 finite values in chronological order as `series`. No test data leaves the application unless the operator exports it.
