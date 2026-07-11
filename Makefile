.PHONY: install test seed serve eval up down clean

PY ?= python3

install:
	$(PY) -m pip install -e '.[dev]'

test:
	$(PY) -m unittest discover tests -v

# assumes Neo4j is up on the URI in .env
seed:
	$(PY) -m ira.kg.loader --path data/KG_dataset.xlsx

serve:
	uvicorn ira.api.main:app --host 0.0.0.0 --port 8000 --reload

eval:
	$(PY) -m ira.evaluate --gold evaluation/gold_queries.jsonl

up:
	docker compose up -d --build
	@echo "Ira starting on http://localhost:8000  ·  Neo4j at http://localhost:7474"

down:
	docker compose down

clean:
	find . -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
