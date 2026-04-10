.PHONY: dev test lint migrate serve

dev:
	docker compose -f infra/docker-compose.yml up -d

test:
	uv run pytest -v

lint:
	@echo "lint: no linter configured"

migrate:
	uv run python -c "from app.db import migrate; migrate()"

serve:
	uv run uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload
