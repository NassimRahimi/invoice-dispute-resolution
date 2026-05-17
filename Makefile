.PHONY: install test lint type quality run-api sample clean

install:
	python -m pip install --upgrade pip
	pip install -e .[dev]

test:
	PYTHONPATH=src pytest -q

lint:
	ruff check src tests

type:
	mypy src

quality: lint type test

run-api:
	uvicorn invoice_dispute_resolution.api.app:app --reload --port 8080

sample:
	idr sample

clean:
	find . -name "__pycache__" -type d -prune -exec rm -rf {} +
	find . -name ".DS_Store" -delete
	rm -rf .pytest_cache .mypy_cache .ruff_cache .coverage htmlcov dist build *.egg-info .audit
