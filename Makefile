PYTHON ?= python3

.PHONY: help test lint check index-kb evaluate-rag serve

help:
	@echo "Targets: test lint check index-kb evaluate-rag serve"
	@echo "Override PYTHON=python on Windows if python3 is not on PATH."

test:
	$(PYTHON) -m pytest -q

lint:
	$(PYTHON) -m ruff check src tests scripts api

check: lint test

index-kb:
	$(PYTHON) -m scripts.index_kb --provider fake

evaluate-rag:
	$(PYTHON) -m src.evaluate_rag --split dev

serve:
	$(PYTHON) -m uvicorn api.main:app --host 127.0.0.1 --port 8000
