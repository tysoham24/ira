# Architecture

## Data model

Neo4j nodes: `Customer(id)`, `Stock(code, description)`, `Country(name)`,
`Transaction(index, invoiceNumber, quantity, price, invoiceDate)`.

Edges: `(Transaction)-[:CONTAINS]->(Stock)`,
`(Transaction)-[:MADE_BY]->(Customer)`,
`(Customer)-[:LOCATED_IN]->(Country)`,
`(Stock)-[:POPULAR_IN]->(Country)`.

The loader (`ira/kg/loader.py`) is one batched `UNWIND ... MERGE` per
1000-row batch. Constraints (`stock_code`, `customer_id`, `country_name`,
`tx_index UNIQUE`) make the load idempotent — re-running skips existing
transactions and merges into existing entity nodes.

## Retrieval

### NL → Cypher

`ira/retrieval/cypher.py` composes a prompt of: the schema DDL, four
few-shot (question, Cypher) pairs from `ira/kg/schema.py`, then the user's
question. The LLM (LiteLLM-routed) returns Cypher. We strip fences,
enforce a `LIMIT`, and run the guardrail check — anything containing a
mutation keyword raises before the query ever hits Neo4j. Rows come back
as plain dicts.

### Vector search

`ira/retrieval/vector.py` pulls `(Stock.code, Stock.description)` once at
startup and encodes descriptions with sentence-transformers
(`all-MiniLM-L6-v2`, 384-d, L2-normalized). Search is a dense matmul —
the dataset is small enough that FAISS is unnecessary; the interface is
the same shape (`search(q, top_k)`), so swapping later is a rewrite of
one class.

### Subgraph context

`ira/retrieval/graph.py` takes an anchor set (stock codes, customer ids,
or country names), expands `hops` steps via variable-length MATCH, and
returns `{"nodes": [...], "edges": [...]}` in Cytoscape.js format. The
dashboard renders that directly.

### Hybrid — RRF

`ira/retrieval/hybrid.py` fuses the two rankings with Reciprocal Rank
Fusion (Cormack, Clarke & Buettcher 2009). Both retrievers produce a list
of `Stock.code`s; RRF assigns `sum_i 1/(k + rank_i)` and re-ranks. RRF is
attractive here because:

- it's parameter-light (one constant `k`, default 60),
- it doesn't require the two retrievers to produce comparable scores (the
  cypher path doesn't produce a score at all — just an order),
- it's robust when one retriever fails (empty ranking simply contributes
  nothing to any doc's score).

Failure mode: if the LLM returns nonsense Cypher, the guardrail rejects
it and the hybrid falls back to vector-only. The response includes the
`cypher_error` field so the failure is visible in the dashboard.

## LLM routing

`ira/llm.py` is a one-function shim around `litellm.completion`. The model
string carries the provider (`ollama/...`, `openai/...`,
`anthropic/...`). LiteLLM reads `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` /
etc. from env — Ira never touches those directly. Default is
`ollama/llama3.1:8b`, running against the Ollama container in the compose
file, so a fresh clone works without any API keys.

If LiteLLM isn't installed, `chat()` falls back to a deterministic
template (see `ira/llm.py::_mock_reply`). This is what the unit tests use
so CI doesn't need a model.

## Service

`ira/api/main.py` is FastAPI: `/health`, `/stats` (Neo4j counts for the
dashboard header), `/query` (the hybrid retrieval), and `/graph` (arbitrary
subgraph extraction). CORS is fully open — the dashboard is served from
the same origin, so relaxing CORS is only relevant if you cross-mount.

The vector index is built in the FastAPI `lifespan`, so the first
`/query` after boot doesn't pay the embedding cost. If Neo4j isn't up at
boot the index build is deferred (the service still starts; `/query`
returns a 500 with a clear message until Neo4j reconnects).

## Dashboard

`dashboard/` is one HTML, one CSS, one JS. It loads Cytoscape and the
`cose-bilkent` layout via CDN, renders KPIs (`/stats`), lets the user
type a question, posts to `/query`, and displays: the generated Cypher
(read-only, syntax-highlighted-ish), the fused RRF ranking, the raw
cypher rows, the vector hits, latency, and the induced subgraph as an
interactive graph. Nodes are colored by label; edges labelled by
relationship type.
