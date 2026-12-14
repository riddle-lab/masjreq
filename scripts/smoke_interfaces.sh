#!/usr/bin/env bash
# Final integration smoke: FastAPI up, context chat hero, frontend typecheck.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "=== 1. API health"
uv run python -m data360.api > /tmp/data360-api-smoke.log 2>&1 &
API_PID=$!
trap 'kill $API_PID 2>/dev/null' EXIT
for _ in $(seq 1 40); do
  curl -sf http://127.0.0.1:8000/api/v1/health >/dev/null && break
  sleep 0.25
done
curl -s http://127.0.0.1:8000/api/v1/health; echo

echo "=== 2. Hero context chat (UC-1)"
curl -s -X POST http://127.0.0.1:8000/api/v1/chat/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"New USD 10M FX swap with Bank X: is there limit headroom?"}' \
  | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["decision"]=="refer"; print(d["summary"][:240])'

echo "=== 3. Frontend typecheck"
(cd frontend && npm run typecheck)

echo "SMOKE OK"
