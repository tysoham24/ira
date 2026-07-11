"""Coverage stats you'd want in a dashboard header."""

from ira.kg.loader import _driver


def snapshot() -> dict:
    with _driver().session() as s:
        counts = s.run("""
            MATCH (n) RETURN labels(n)[0] AS label, count(n) AS n
        """).data()
        rels = s.run("""
            MATCH ()-[r]->() RETURN type(r) AS type, count(r) AS n
        """).data()
    return {
        "nodes": {c["label"]: c["n"] for c in counts},
        "relationships": {r["type"]: r["n"] for r in rels},
    }
