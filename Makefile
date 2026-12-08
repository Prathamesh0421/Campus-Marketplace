# Keep this plain: macOS ships GNU Make 3.81.
.PHONY: help up down logs ps psql migrate test

help: ## List targets
	@grep -E '^[a-z]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*## /\t/'

up: ## Start all local services and wait until they are healthy
	@test -f .env || { echo "Missing .env. Run: cp .env.example .env"; exit 1; }
	docker compose up -d --wait
	docker compose run --rm rustfs-init

down: ## Stop services (data volumes are kept)
	docker compose down

logs: ## Follow logs from all services (Ctrl+C to stop)
	docker compose logs -f --tail=50

ps: ## Show service status and health
	docker compose ps

psql: ## Open a psql shell inside the Postgres container
	docker compose exec postgres sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

migrate: ## Run Django migrations in the api container
	docker compose exec api python manage.py migrate

test: ## Run backend tests (needs `make up`; reads DATABASE_URL from .env)
	cd backend && set -a && . ../.env && set +a && uv run pytest
