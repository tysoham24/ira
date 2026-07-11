#!/usr/bin/env bash
# Quick sanity: hit /health, /stats, /query.
set -euo pipefail
BASE="${BASE:-http://localhost:8000}"
echo "GET $BASE/health"
curl -s "$BASE/health" | python3 -m json.tool
echo
echo "GET $BASE/stats"
curl -s "$BASE/stats" | python3 -m json.tool
echo
echo "POST $BASE/query"
curl -s -X POST "$BASE/query" -H "Content-Type: application/json" \
  -d '{"question": "What are the top selling products in France?"}' \
  | python3 -m json.tool
