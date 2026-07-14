.PHONY: install test lint run

install:
	python -m pip install -e '.[dev]'

test:
	pytest --cov=subscription_agent --cov-report=term-missing

lint:
	ruff check .

run:
	uvicorn subscription_agent.api:app --reload

