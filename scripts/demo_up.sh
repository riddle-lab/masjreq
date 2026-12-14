#!/usr/bin/env bash
# Start Data360 API + frontend for local demo.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -f .env ]]; then
  cp .env.example .env
fi

uv sync --group dev >/dev/null
uv run python -m data360.demo

API_HOST="${APP_HOST:-127.0.0.1}"
API_PORT="${APP_PORT:-8000}"

# Stop previous demo processes we started (best-effort).
if [[ -f .demo_api.pid ]]; then
  kill "$(cat .demo_api.pid)" 2>/dev/null || true
  rm -f .demo_api.pid
fi
if [[ -f .demo_ui.pid ]]; then
  kill "$(cat .demo_ui.pid)" 2>/dev/null || true
  rm -f .demo_ui.pid
fi

uv run python -m data360.api >/tmp/data360-api.log 2>&1 &
echo $! > .demo_api.pid

if [[ -f frontend/package.json ]]; then
  if [[ ! -d frontend/node_modules ]]; then
    (cd frontend && npm ci)
  fi
  (cd frontend && npm run dev >/tmp/data360-ui.log 2>&1) &
  echo $! > .demo_ui.pid
fi

# Wait for API health
for _ in $(seq 1 40); do
  if curl -sf "http://${API_HOST}:${API_PORT}/api/v1/health" >/dev/null; then
    break
  fi
  sleep 0.25
done

echo "Data360 API  → http://${API_HOST}:${API_PORT}/docs"
echo "Data360 UI   → http://127.0.0.1:3000"
echo "Logs: /tmp/data360-api.log  /tmp/data360-ui.log"
echo "Stop with: kill \$(cat .demo_api.pid .demo_ui.pid 2>/dev/null)"
