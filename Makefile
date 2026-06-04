.PHONY: install run test lint format check docker-build docker-run docker-up docker-down health

install:
	pip install -r requirements.txt

run:
	flask --app app:create_app run --host 0.0.0.0 --port 5001

test:
	pytest

lint:
	ruff check app tests

format:
	ruff check --fix app tests
	black app tests

check:
	ruff check app tests
	black --check app tests
	mypy app tests
	pytest

docker-build:
	docker build -t ai-code-quality-assistant .

docker-run:
	docker run --rm -p 5001:5001 --env-file .env ai-code-quality-assistant

docker-up:
	docker compose up --build

docker-down:
	docker compose down

health:
	curl -s http://127.0.0.1:5001/health | python3 -m json.tool