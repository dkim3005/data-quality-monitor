# Data Quality Monitor

Continuous data quality monitoring for the feeds that drive investment
systems. Profiles each inbound feed, runs checks across five quality
dimensions, and produces a per-feed scorecard plus a consolidated exception
queue.

## Quality dimensions

- **Completeness** — missing records, batch count vs. expected.
- **Timeliness** — staleness and SLA latency.
- **Validity** — non-positive prices, negative quantities, unmapped codes.
- **Accuracy** — outlier moves, cross-rate inconsistency.
- **Consistency** — duplicate records, conflicting values.

## Monitored feeds

Pricing, FX rates, custodian positions, index constituents, and credit
ratings — each scored 0–100 and tagged healthy / watch / degraded.

## Stack

- Backend: FastAPI (port 15001)
- Frontend: Next.js 15 (port 15000)

## Run

```bash
python3 api.py
cd web && npm install && npm run build && npm start
```

Open http://localhost:15000

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Service health |
| GET | `/api/dashboard` | All feeds, scores, exception queue |
| GET | `/api/feed/{id}` | Single-feed detail with issues |
