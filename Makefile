PYTHON ?= python3

.PHONY: help setup test lint check index index-kb demo eval-rag eval-triage serve docker-up

help:
	@echo "Targets: setup test lint check index demo eval-rag eval-triage serve docker-up"
	@echo "Override PYTHON=python on Windows if python3 is not on PATH."

test:
	$(PYTHON) -m pytest -q

lint:
	$(PYTHON) -m ruff check src tests scripts api

check: lint test

index-kb:
	$(PYTHON) -m scripts.index_kb

index: index-kb

setup:
	$(PYTHON) -m pip install -r requirements.txt -r requirements-experiments.txt

demo: index
	$(PYTHON) -m src.evaluate_screenshots --provider fake

evaluate-rag:
	$(PYTHON) -m src.evaluate_rag --split dev

eval-rag: evaluate-rag

eval-triage:
	$(PYTHON) -m src.evaluate --split dev --max-cost-usd 1

serve:
	$(PYTHON) -m uvicorn api.main:app --host 127.0.0.1 --port 8000

docker-up:
	docker compose up --build
