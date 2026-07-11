# Ira

Knowledge-graph RAG over a retail transactions dataset. The user asks a
natural-language question; Ira runs it through **two retrievers in parallel**
— an LLM-generated Cypher query against a Neo4j KG, and a dense embedding
search over product descriptions — fuses the two rankings, and returns the
result along with the induced KG subgraph so the answer is inspectable.

Interactive dashboard at `/` (Cytoscape.js), FastAPI service at `/query`,
runs against a local Neo4j and a local LLM out of the box (no API keys
required). One `docker compose up` and one shell command to load the data.

```
       question
          │
          ├──► NL→Cypher  (LLM, guardrailed to read-only) ──► Neo4j rows
          │                                                       │
          └──► vector search (sentence-transformers, cosine)       │
                    │                                              │
                    └───► Reciprocal Rank Fusion ◄─────────────────┘
                                    │
                                    ▼
                            fused top-k codes
                                    │
                                    ▼
                         2-hop KG subgraph
                       (rendered in dashboard)
```

## Why this instead of vector-only RAG

Retail questions are mostly about relationships — "products popular in
France", "customers who buy X also buy Y", "spend by country in Q4". A
plain vector store treats every document as a bag of tokens; the
interesting join structure is in the graph. But a pure KG approach misses
paraphrase ("mug" vs "cup") and never handles typos.

Hybrid is the right answer: the KG gives you exact structural queries
(counts, aggregates, N-hop traversals), the vector index handles fuzzy
lexical match on descriptions, and RRF combines the two rankings without
either dominating. The `evaluation/` harness reports P@k, R@k, MRR, and
latency for each strategy separately so the tradeoff is measured, not
asserted.

## What's inside

```
ira/
├── ira/
│   ├── config.py            env-driven config, Cypher guardrail
│   ├── llm.py               LiteLLM shim — one env var swaps provider
│   ├── kg/
│   │   ├── schema.py        node/edge types, few-shot examples
│   │   ├── loader.py        batched UNWIND MERGE, idempotent
│   │   └── stats.py         node/edge counts for the dashboard
│   ├── retrieval/
│   │   ├── cypher.py        NL→Cypher (schema + few-shot + LIMIT + guardrail)
│   │   ├── vector.py        MiniLM embeddings, cosine, top-k
│   │   ├── graph.py         subgraph extraction (variable-hop MATCH)
│   │   └── hybrid.py        RRF fusion of the two rankings
│   ├── api/                 FastAPI service (/health /stats /query /graph)
│   └── evaluate.py          P@k / R@k / MRR / latency harness
├── dashboard/               static: Cytoscape.js graph + query panel
├── evaluation/gold_queries.jsonl   30 hand-labelled questions
├── tests/                   unit tests (no Neo4j needed — mocked LLM path)
├── data/KG_dataset.xlsx     source data
├── docker-compose.yml       neo4j + ollama + ira
├── scripts/seed.sh          bring stack up + load data + pull model
└── scripts/smoke.sh         hit /health /stats /query
```

## Run it

```bash
cp .env.example .env
make up                      # docker-compose: neo4j + ollama + ira
bash scripts/seed.sh         # waits for Neo4j, pulls llama3.1:8b, loads KG
open http://localhost:8000
```

The first `ollama pull llama3.1:8b` takes a few minutes (model download).
Subsequent boots are instant. To swap in OpenAI/Anthropic, edit `.env`:

```
IRA_LLM=openai/gpt-4o-mini
OPENAI_API_KEY=sk-...
```

Everything else is the same — the LiteLLM shim in `ira/llm.py` routes it.

## Guardrails

NL→Cypher is a code path an attacker can influence. Every generated query
passes through `guardrail_check_cypher` in `ira/config.py`, which rejects
any of `CREATE / MERGE / DELETE / DETACH / SET / REMOVE / DROP / CALL db.*
/ LOAD CSV / FOREACH`, and requires `MATCH` + `RETURN`. A `LIMIT` is
enforced if the model omits it.

## Evaluation

```bash
make eval
```

Runs the 30 gold queries through cypher-only, vector-only, and hybrid
strategies and prints:

```json
{
  "n": 30, "k": 8,
  "strategies": {
    "vector": { "p@8": ..., "r@8": ..., "mrr": ..., "latency_ms_p50": ..., "latency_ms_p99": ... },
    "cypher": { ... },
    "hybrid": { ... }
  }
}
```

Latencies are wall-clock, including the LLM call (so cypher-only is slower
than vector-only by an order of magnitude — that's the point).

## Tests

```bash
make test
```

Unit tests cover the Cypher guardrail (allowed/denied keywords), the
sanitizer (```` ``` ```` stripping, LIMIT injection), the RRF math (perfect
overlap, disagreement, missing-from-one), and the evaluation arithmetic
(P@k / R@k / MRR / percentile edge cases). All run without Neo4j —
retrieval tests use the mocked LLM path.

## Scope

Not implemented, on purpose:

- Retrieval-augmented generation of the *final answer text* (Ira returns
  structured results; adding a `POST /answer` that feeds the subgraph +
  rows to the LLM for a written reply is ~30 lines).
- Multi-turn conversation state — each `/query` is stateless.
- Sub-second Cypher generation (needs a fine-tuned model, out of scope).
- Cross-tenant isolation — the schema assumes one dataset.

Each is a concrete follow-up.

MIT.
