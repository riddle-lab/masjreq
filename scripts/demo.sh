#!/usr/bin/env bash
# Data360 Mashreq demo — seed + verify key API surfaces.
# Usage: ./scripts/demo.sh
set -euo pipefail
cd "$(dirname "$0")/.."

step() { printf '\n==> %s\n' "$*"; }
info() { printf '    %s\n' "$*"; }

if [[ ! -f .env ]]; then
  cp .env.example .env
fi

step "1/4 Sync + seed (sources → lakehouse → KP → contexts)"
uv sync --group dev >/dev/null
uv run python -m data360.demo

step "2/4 Start API if needed"
API_HOST="${APP_HOST:-127.0.0.1}"
API_PORT="${APP_PORT:-8000}"
if ! curl -sf "http://${API_HOST}:${API_PORT}/api/v1/health" >/dev/null; then
  uv run python -m data360.api >/tmp/data360-api.log 2>&1 &
  echo $! > .demo_api.pid
  for _ in $(seq 1 40); do
    curl -sf "http://${API_HOST}:${API_PORT}/api/v1/health" >/dev/null && break
    sleep 0.25
  done
fi

step "3/4 Smoke key endpoints"
curl -sf "http://${API_HOST}:${API_PORT}/api/v1/health" | head -c 200; echo
curl -sf "http://${API_HOST}:${API_PORT}/api/v1/bi/today" | head -c 200; echo
curl -sf -X POST "http://${API_HOST}:${API_PORT}/api/v1/chat/ask" \
  -H 'Content-Type: application/json' \
  -d '{"question":"New USD 10M FX swap with Bank X: is there limit headroom?","use_case_id":"UC-CPTY-LIMIT"}' \
  | head -c 400; echo
curl -sf "http://${API_HOST}:${API_PORT}/api/v1/lakehouse/status" | head -c 200; echo
curl -sf "http://${API_HOST}:${API_PORT}/api/v1/knowledge/status" | head -c 200; echo
curl -sf "http://${API_HOST}:${API_PORT}/api/v1/contexts/status" | head -c 200; echo

step "4/4 Demo ready"
info "UI:  make demo-ui  → http://127.0.0.1:3000"
info "Or:  ./scripts/demo_up.sh"
info "Hero Q: New USD 10M FX swap with Bank X: is there limit headroom?"
