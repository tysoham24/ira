"""Thin LiteLLM shim: one call site so provider swaps are one env var.

Falls back to a heuristic mock when LiteLLM isn't installed (so tests
still run in a clean CI without model dependencies)."""

from __future__ import annotations

from ira.config import config

try:  # pragma: no cover - optional dep
    import litellm
    _HAS_LITELLM = True
except Exception:
    _HAS_LITELLM = False


def chat(system: str, user: str, temperature: float | None = None) -> str:
    """Single-turn completion. Returns the assistant string."""
    if not _HAS_LITELLM:
        return _mock_reply(user)
    rsp = litellm.completion(
        model=config.llm_model,
        temperature=(temperature if temperature is not None
                     else config.llm_temperature),
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}],
        api_base=(config.ollama_base
                  if config.llm_model.startswith("ollama/") else None),
    )
    return rsp["choices"][0]["message"]["content"].strip()


def _mock_reply(user: str) -> str:
    """Deterministic fallback for tests: dispatch on the *last* question
    line (the prompt template includes few-shot examples above, so
    keyword-matching the full prompt is meaningless)."""
    q = _last_question(user).lower()
    if "country" in q or "region" in q:
        return ("MATCH (c:Customer)-[:LOCATED_IN]->(co:Country)\n"
                "RETURN co.name AS country, COUNT(DISTINCT c) AS customers\n"
                "ORDER BY customers DESC LIMIT 20")
    if ("top" in q or "best" in q or "most" in q) and (
            "product" in q or "item" in q or "selling" in q):
        return ("MATCH (t:Transaction)-[:CONTAINS]->(s:Stock)\n"
                "RETURN s.code AS code, s.description AS description, "
                "SUM(t.quantity) AS q\n"
                "ORDER BY q DESC LIMIT 10")
    return ("MATCH (t:Transaction)-[:CONTAINS]->(s:Stock)\n"
            "RETURN s.code AS code, s.description AS description, "
            "t.quantity, t.price LIMIT 20")


def _last_question(prompt: str) -> str:
    for line in reversed(prompt.strip().splitlines()):
        s = line.strip()
        if s.lower().startswith("q:"):
            return s[2:].strip()
    return prompt
