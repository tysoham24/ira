"""Runtime configuration, all from env. Never hard-code a key."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class Config:
    # --- Neo4j -----------------------------------------------------------
    neo4j_uri: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_user: str = os.getenv("NEO4J_USER", "neo4j")
    neo4j_password: str = os.getenv("NEO4J_PASSWORD", "changeme-in-.env")

    # --- LLM (via LiteLLM: model string carries the provider prefix) -----
    # Examples:
    #   "ollama/llama3.1:8b"             (local, no key required)
    #   "openai/gpt-4o-mini"             (needs OPENAI_API_KEY)
    #   "anthropic/claude-3-5-haiku"     (needs ANTHROPIC_API_KEY)
    llm_model: str = os.getenv("IRA_LLM", "ollama/llama3.1:8b")
    llm_temperature: float = float(os.getenv("IRA_LLM_TEMPERATURE", "0.0"))
    # LiteLLM reads OLLAMA_API_BASE / OPENAI_API_KEY / etc. from env directly.
    ollama_base: str = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")

    # --- embeddings (product descriptions) -------------------------------
    embed_model: str = os.getenv(
        "IRA_EMBED", "sentence-transformers/all-MiniLM-L6-v2")

    # --- retrieval / evaluation ------------------------------------------
    top_k: int = int(os.getenv("IRA_TOPK", "8"))
    graph_hops: int = int(os.getenv("IRA_HOPS", "2"))
    max_cypher_rows: int = int(os.getenv("IRA_MAX_ROWS", "50"))


config = Config()


def guardrail_check_cypher(cypher: str) -> None:
    """Reject Cypher that mutates the graph. NL→Cypher is a code path an
    attacker can influence, so we treat it as untrusted and only allow
    read-shaped queries."""
    lowered = cypher.lower()
    banned = ("create ", "merge ", "delete", "detach", "set ", "remove ",
              "drop ", "call db.", "load csv", "foreach")
    for kw in banned:
        if kw in lowered:
            raise ValueError(f"generated Cypher contains disallowed keyword: {kw!r}")
    if "match" not in lowered and "return" not in lowered:
        raise ValueError("generated Cypher must contain MATCH/RETURN")
