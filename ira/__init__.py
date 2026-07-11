"""Ira — Knowledge-Graph RAG over retail transactions.

Hybrid retrieval (KG subgraph + vector) with a natural-language →
Cypher generator, served as FastAPI, backed by Neo4j and an LLM you
configure via LiteLLM (Ollama, OpenAI, Anthropic — one env var).
"""

__version__ = "0.2.0"
