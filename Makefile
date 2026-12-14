.PHONY: help setup lint format test demo demo-api demo-ui seed lakehouse simdata simdata-full core-up core-down frontend-check

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "%-14s %s\n", $$1, $$2}'

setup: ## Install dependencies and create .env
	uv sync --all-groups
	cp -n .env.example .env || true

lint: ## Run Ruff checks
	uv run ruff check .

format: ## Format with Ruff
	uv run ruff format .

test: ## Run pytest
	uv run pytest

seed: ## Full demo seed: sources → lakehouse → KP → contexts
	uv run python -m data360.demo

lakehouse: ## Run Bronze → Silver → Gold medallion pipeline
	uv run python -m data360.lakehouse run-all

simdata: ## Generate smoke simdata fixtures into ./data (WS-A)
	uv run python -m data360.simdata --profile smoke

simdata-full: ## Generate full demo-scale simdata into ./data (WS-A)
	uv run python -m data360.simdata --profile full

core-up: ## Start PostgreSQL (optional metadata store)
	docker compose --profile core up -d

core-down: ## Stop PostgreSQL
	docker compose --profile core down

demo-api: ## Run FastAPI on :8000
	uv run python -m data360.api

demo-ui: ## Run Next.js console on :3000
	cd frontend && npm run dev

demo: ## One-command demo: seed + start API + UI
	@test -f .env || cp .env.example .env
	uv sync --group dev
	uv run python -m data360.demo
	@echo ""
	@echo "Data360 demo seeded (sources → lakehouse → KP → contexts)."
	@echo "  API:  http://127.0.0.1:8000/docs"
	@echo "  UI:   http://127.0.0.1:3000"
	@echo ""
	./scripts/demo_up.sh

frontend-check: ## Frontend typecheck + vitest
	cd frontend && npm run typecheck && npm test
