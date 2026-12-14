# AGENTS.md — Data360 Mashreq Demo

## Intent

Build a **demo-grade** Data360 + Context Layer platform for the Mashreq treasury RFP simulation. QuickCart phase gates do **not** apply. Keep the engineering spirit: typed Python, Pydantic contracts, tests, ruff, no silent failures, UTC, string/Decimal money.

## Non-negotiables

- Implementation lives under `src/data360/`.
- Shared contracts: project store `internal/data360-contracts.md` (IDs, APIs, ownership).
- Plan: project store `plans/data360-mashreq-demo.plan.md`.
- Do not reintroduce retail/QuickCart domain code.
- Do not invent APIs that conflict with the contracts file; extend contracts deliberately.
- Every task needs relevant tests. Run:

  ```bash
  uv run ruff check .
  uv run pytest
  ```

## Personas

- Business → `/b/*`
- Engineering → `/e/*`

## Run

```bash
make demo
```
