.DEFAULT_GOAL := help
.PHONY: help setup dev api worker web test e2e lint typecheck check api-types

help: ## Lista os comandos
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z0-9_-]+:.*## / {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

setup: ## Instala dependências do backend e do frontend
	cd backend && uv sync
	cd frontend && npm install

dev: ## Sobe API, worker e Vite juntos (Procfile)
	uv run --project backend honcho -f Procfile start

api: ## Só a API (http://127.0.0.1:8000/docs)
	cd backend && uv run book-studio-api

worker: ## Só o worker de jobs
	cd backend && uv run book-studio-worker

web: ## Só o frontend (http://localhost:5173)
	cd frontend && npm run dev

api-types: ## Gera os tipos TS a partir do OpenAPI (não precisa da API no ar)
	cd frontend && npm run api:types

test: ## Testes do backend e do frontend
	cd backend && uv run pytest
	cd frontend && npm test -- --passWithNoTests

e2e: ## Playwright: sobe API, worker e build do web em portas próprias (8100/5174)
	cd frontend && npm run test:e2e

lint: ## Ruff + fronteiras entre contextos (import-linter) + Biome
	cd backend && uv run ruff check . && uv run ruff format --check . && uv run lint-imports
	cd frontend && npm run lint

typecheck: ## Mypy strict + tsc
	cd backend && uv run mypy
	cd frontend && npm run typecheck

check: lint typecheck test ## Tudo
