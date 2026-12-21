# Quantum Infra

Foundation-model-grade **inference, model routing, and physical-world data APIs**, with a developer console for playground tests, routing explanations, telemetry, usage, and key management.

The gateway speaks OpenAI-compatible `/v1/chat/completions`, scores Quantum domain models against frontier endpoints, and serves Maryland grid, drone-inspection, and RTL-to-PPA datasets. Local mock inference works with no vendor keys; configured upstream keys are proxied transparently.

## Quick start

```bash
make install
make backend-dev   # http://localhost:8000
make console-dev   # http://localhost:5173
```

Demo console key: `qk_live_quantum_demo_console`

```bash
curl http://localhost:8000/healthz
curl http://localhost:8000/v1/models
curl http://localhost:8000/v1/route \
  -H "Content-Type: application/json" \
  -d '{"prompt":"Forecast PJM LMP for the BGE feeder","strategy":"domain_auto"}'
```

## What's inside

| Path | Role |
| --- | --- |
| `backend/` | FastAPI gateway: routing, inference, data APIs, keys, rate limits, metering |
| `console/` | Vite + React + TypeScript developer console |
| `docs/API_REFERENCE.md` | Endpoint reference |
| `docker-compose.yml` | Backend on `:8000`, console on `:8080` |

## Routing strategies

- `cost_optimal` — minimize estimated token cost
- `latency_first` — minimize published p50 latency
- `quality_max` — maximize quality score
- `domain_auto` — classify the prompt (`grid`, `drone`, `silicon`, `general`) and prefer the matching specialist

Pass `x-quantum-strategy` on `/v1/chat/completions`, or set `"model": "auto"`.

## Tests

```bash
make test
```

Backend: `pytest` for routing, inference, data APIs, key auth, rate limiting, and usage metering.  
Console: `npm test` and `npm run build`.

## Docker

```bash
docker compose up --build
```

Console: [http://localhost:8080](http://localhost:8080) · API: [http://localhost:8000/docs](http://localhost:8000/docs)
