.PHONY: help install dev lint format check run build up down logs clean

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

install: ## Install production dependencies
	uv sync --no-dev

dev: ## Install all dependencies including dev
	uv sync

lint: ## Run ruff linter
	uv run ruff check app

format: ## Format code with ruff
	uv run ruff format app
	uv run ruff check --fix app

check: ## Run all checks (lint + format check)
	uv run ruff format --check app
	uv run ruff check app

run: ## Run the app locally with uvicorn
	uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

build: ## Build Docker image
	docker build -t url-shortener:latest .

up: ## Start docker-compose services
	docker compose up --build -d

down: ## Stop docker-compose services
	docker compose down

logs: ## Show docker-compose logs
	docker compose logs -f

clean: ## Clean up docker volumes and cache
	docker compose down -v
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .ruff_cache -exec rm -rf {} + 2>/dev/null || true
