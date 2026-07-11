"""NL question → Cypher query, executed against Neo4j.

The prompt bakes in the schema and 4 few-shot examples. All generated
Cypher passes through a guardrail (no CREATE/MERGE/DELETE/SET, LIMIT
enforced). Result rows are returned as plain dicts."""

from __future__ import annotations

import re

from ira.config import config, guardrail_check_cypher
from ira.kg.loader import _driver
from ira.kg.schema import FEWSHOT, SCHEMA_TEXT
from ira.llm import chat


SYSTEM = """\
You translate a user's natural-language question about retail data into a
single Cypher query for Neo4j. Return ONLY the Cypher — no markdown, no
prose, no ``` fences. The query must be read-only (MATCH / RETURN /
OPTIONAL MATCH / WITH / WHERE). Never write CREATE, MERGE, DELETE, SET,
REMOVE, DROP, CALL db.*, or LOAD CSV. Always include a LIMIT clause.
"""


def _prompt(question: str) -> str:
    fewshot = "\n\n".join(f"Q: {q}\nCypher: {c}" for q, c in FEWSHOT)
    return (f"Schema:\n{SCHEMA_TEXT}\n"
            f"Examples:\n{fewshot}\n\n"
            f"Q: {question}\nCypher:")


def _sanitize(text: str) -> str:
    # Strip fenced blocks, leading "cypher" tags, whitespace.
    text = re.sub(r"^```(?:cypher)?\s*", "", text.strip(), flags=re.I)
    text = re.sub(r"\s*```$", "", text.strip())
    return text.strip()


def _ensure_limit(cypher: str, cap: int) -> str:
    if re.search(r"\blimit\s+\d+\b", cypher, re.I):
        return cypher
    return cypher.rstrip("; \n") + f"\nLIMIT {cap}"


def generate(question: str) -> str:
    """NL → validated Cypher string."""
    raw = chat(SYSTEM, _prompt(question))
    cypher = _sanitize(raw)
    guardrail_check_cypher(cypher)
    return _ensure_limit(cypher, config.max_cypher_rows)


def run(cypher: str) -> list[dict]:
    with _driver().session() as sess:
        return sess.run(cypher).data()


def answer(question: str) -> dict:
    cypher = generate(question)
    rows = run(cypher)
    return {"question": question, "cypher": cypher, "rows": rows}
