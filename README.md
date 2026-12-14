# Data360 — Mashreq Treasury RFP Demo

Demo-grade platform that simulates Virtusa’s Mashreq Bank treasury data proposal: a unified **Data360** lakehouse (medallion → data products) and **Context Layer** (knowledge products, context definition, runtime orchestration) under one roof.

This repository started from a QuickCart learning scaffold. Retail/e-commerce domain code has been removed. Package name is **`data360`**.

## Personas

| Persona | Route prefix | Focus |
|---|---|---|
| Business | `/b/*` | BI dashboards + context chat |
| Data Engineering | `/e/*` | Pipelines, governance/DQ, KP & context engineering, connectors, agents |

## Use cases

1. Counterparty limit headroom  
2. Credit decision  
3. Funding & liquidity placement  
4. FX swaps / trades daily PnL  

## Quick start

```bash
make setup          # uv sync + .env
make demo           # seed + start API and UI
```

- API docs: http://127.0.0.1:8000/docs  
- Console: http://127.0.0.1:3000  

```bash
uv run ruff check .
uv run pytest
cd frontend && npm ci && npm run typecheck && npm test
```

Optional Postgres (metadata): `make core-up`.

## Architecture (demo)

- **FastAPI** (`src/data360/`) — workstream routers under `/api/v1/*`  
- **Next.js** (`frontend/`) — Business + Engineering shells  
- **Storage** — local `data/` lake (Parquet/DuckDB by workstreams) + optional Postgres schemas  
- **Private AI** — deterministic fallback by default (`ASSISTANT_PROVIDER=deterministic`)

Shared contracts for parallel workers: see the project store `internal/data360-contracts.md` and plan `plans/data360-mashreq-demo.plan.md`.

## Workstream ownership (do not collide)

| Area | Package / routes |
|---|---|
| Simulated data & docs | `src/data360/simdata/`, `data/sources/`, `data/docs/` |
| Medallion / DPs | `src/data360/lakehouse/`, `/api/v1/lakehouse`, `/e/pipelines|medallion|catalog` |
| Knowledge products | `src/data360/knowledge/`, `/api/v1/knowledge`, `/e/knowledge` |
| Contexts + chat | `src/data360/contexts/`, `/api/v1/contexts|chat`, `/e/contexts`, `/b/ask` |
| BI UI | `src/data360/bi/`, `/api/v1/bi`, `/b/*` dashboards |
| Connectors / agents / AI | `connectors/`, `agents/`, `ai/`, `/e/connectors|agents|ai` |

## License / intent

Internal demo / RFP simulation — not a production banking system.
