# V2 API additions

The V1 endpoints remain backward compatible.

| Endpoint | Method | Contract |
|---|---|---|
| /api/v2/field | GET | Packaged field study metadata, fold audit and metric summaries and paired comparisons (no live test tuning) |
| /api/v2/alpha | POST | Input value [0,1], uncertainty [0,1], 3–129 alpha planes; nested exact endpoint arrays and quadrature centroid |
| /api/v2/certified-control | POST | Bounded projected plant inputs; contraction certificate and simulated trajectories, envelope, gain, control, errors |

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/v2/alpha -H "Content-Type: application/json" -d '{"value":0.45,"uncertainty":0.35,"planes":65}'
curl -X POST http://127.0.0.1:8000/api/v2/certified-control -H "Content-Type: application/json" -d '{"b":0.16,"kmax":1.2,"noise_bound":0.1,"disturbance_bound":0.02}'
```

The API explicitly rejects uncertifiable scalar gain/plant combinations (422).
A successful response is not certification of a physical plant. All
computations and data remain local; no API key or remote endpoint is needed.
