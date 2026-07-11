"""Hybrid retrieval: combine vector-similarity hits and KG traversal
using Reciprocal Rank Fusion. Small, boring, effective."""

from __future__ import annotations

from collections import defaultdict

from ira.config import config
from ira.retrieval import cypher as cypher_mod
from ira.retrieval import vector as vec_mod
from ira.retrieval import graph as graph_mod


def _rrf(rankings: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    """Reciprocal Rank Fusion (Cormack et al., 2009).
    scores[d] = sum_i 1 / (k + rank_i(d))
    """
    scores: dict[str, float] = defaultdict(float)
    for ranking in rankings:
        for rank, doc in enumerate(ranking):
            scores[doc] += 1.0 / (k + rank + 1)
    return sorted(scores.items(), key=lambda x: -x[1])


def answer(question: str, vec_index: vec_mod.VectorIndex | None = None,
           top_k: int | None = None) -> dict:
    """Full hybrid pipeline: NL→Cypher rows + vector hits, fused."""
    top_k = top_k or config.top_k

    result = {"question": question}

    # 1. Cypher path
    try:
        cypher_rows = cypher_mod.answer(question)
        result["cypher"] = cypher_rows["cypher"]
        result["cypher_rows"] = cypher_rows["rows"]
    except Exception as exc:
        result["cypher_error"] = str(exc)
        cypher_rows = {"rows": []}

    # 2. Vector path (over product descriptions)
    if vec_index is not None:
        v_hits = vec_index.search(question, top_k=top_k)
    else:
        v_hits = []
    result["vector_hits"] = v_hits

    # 3. Fuse by Stock.code (only path where both retrievers produce a
    # comparable identifier — this dataset is retail-heavy).
    cypher_codes = [str(r.get("code")) for r in cypher_rows["rows"]
                    if r.get("code") is not None]
    vector_codes = [h["code"] for h in v_hits]
    fused = _rrf([cypher_codes, vector_codes])
    result["fused"] = [{"code": c, "score": round(s, 4)}
                       for c, s in fused[:top_k]]

    # 4. Subgraph context around the fused top-N (feed to the LLM for a
    # written answer). Cheap: bounded at ~200 nodes.
    if result["fused"]:
        result["subgraph"] = graph_mod.subgraph(
            stocks=[f["code"] for f in result["fused"][:5]])
    return result
