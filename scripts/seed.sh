#!/usr/bin/env bash
# Bring the stack up, wait for Neo4j to accept Bolt, pull the Ollama model,
# and load the KG. Idempotent — safe to re-run.
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose up -d --build neo4j ollama

echo "waiting for Neo4j Bolt (5–20s)..."
for i in {1..60}; do
  if nc -z localhost 7687 2>/dev/null; then echo " ready"; break; fi
  sleep 1
done

echo "pulling Ollama model llama3.1:8b (first time is ~4GB)..."
docker compose exec -T ollama ollama pull llama3.1:8b || true

docker compose up -d ira

echo "loading KG_dataset.xlsx ..."
docker compose exec -T ira python -m ira.kg.loader --path data/KG_dataset.xlsx

echo
echo "done. http://localhost:8000"
