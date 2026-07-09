.PHONY: dev test lint type-check install

install:
	cd backend && uv pip install -e ".[dev]"
	cd backend && python -m spacy download en_core_web_sm

dev:
	cd backend && uvicorn app.main:app --reload --port 8000

test:
	cd backend && pytest

lint:
	cd backend && ruff check .
	cd backend && ruff format --check .

fmt:
	cd backend && ruff format .
	cd backend && ruff check --fix .

type-check:
	cd backend && mypy app

docker-up:
	docker compose up --build

docker-down:
	docker compose down
