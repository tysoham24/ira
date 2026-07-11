"""Retrieval-quality evaluation harness.

For each gold query, run each strategy (cypher, vector, hybrid) and
report precision@k, recall@k, MRR, and latency (p50, p99).

Gold format (`evaluation/gold_queries.jsonl`, one per line):
    {"question": "...", "expected_codes": ["12345", "67890", ...]}
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
from typing import Callable

from ira.config import config
from ira.retrieval import cypher as cypher_mod
from ira.retrieval import hybrid
from ira.retrieval import vector as vec_mod


def _load_gold(path: str) -> list[dict]:
    with open(path) as f:
        return [json.loads(ln) for ln in f if ln.strip()]


def _p_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    if not retrieved:
        return 0.0
    return len(set(retrieved[:k]) & relevant) / k


def _r_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    if not relevant:
        return 0.0
    return len(set(retrieved[:k]) & relevant) / len(relevant)


def _mrr(retrieved: list[str], relevant: set[str]) -> float:
    for i, doc in enumerate(retrieved):
        if doc in relevant:
            return 1.0 / (i + 1)
    return 0.0


def _percentile(xs, q):
    if not xs:
        return 0.0
    xs = sorted(xs)
    i = min(len(xs) - 1, int(q * len(xs)))
    return xs[i]


def evaluate(gold_path: str, k: int | None = None) -> dict:
    k = k or config.top_k
    gold = _load_gold(gold_path)
    if not gold:
        return {"n": 0}

    index = vec_mod.VectorIndex().build()

    strategies: dict[str, Callable[[str], list[str]]] = {
        "vector": lambda q: [h["code"] for h in index.search(q, top_k=k)],
        "cypher": lambda q: [str(r.get("code")) for r in
                             cypher_mod.answer(q)["rows"]
                             if r.get("code") is not None][:k],
        "hybrid": lambda q: [h["code"] for h in
                             hybrid.answer(q, vec_index=index, top_k=k)["fused"]],
    }

    out: dict[str, dict] = {}
    for name, fn in strategies.items():
        precisions, recalls, mrrs, latencies = [], [], [], []
        for g in gold:
            relevant = set(g["expected_codes"])
            t0 = time.perf_counter()
            try:
                got = fn(g["question"])
            except Exception:
                got = []
            latencies.append((time.perf_counter() - t0) * 1000)
            precisions.append(_p_at_k(got, relevant, k))
            recalls.append(_r_at_k(got, relevant, k))
            mrrs.append(_mrr(got, relevant))
        out[name] = {
            f"p@{k}": round(statistics.mean(precisions), 3),
            f"r@{k}": round(statistics.mean(recalls), 3),
            "mrr": round(statistics.mean(mrrs), 3),
            "latency_ms_p50": round(_percentile(latencies, 0.50), 1),
            "latency_ms_p99": round(_percentile(latencies, 0.99), 1),
        }
    return {"n": len(gold), "k": k, "strategies": out}


if __name__ == "__main__":  # pragma: no cover
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold", default="evaluation/gold_queries.jsonl")
    ap.add_argument("-k", type=int, default=None)
    args = ap.parse_args()
    print(json.dumps(evaluate(args.gold, args.k), indent=2))
