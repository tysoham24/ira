"""Dense retrieval over product descriptions.

Embeds every unique Stock.description on load, keeps them in memory
(NumPy matrix + code list). Small enough for this dataset — no FAISS
needed. Swappable for FAISS/Chroma later behind the same interface."""

from __future__ import annotations

import os
from dataclasses import dataclass, field

import numpy as np

from ira.config import config
from ira.kg.loader import _driver


@dataclass
class VectorIndex:
    codes: list[str] = field(default_factory=list)
    descriptions: list[str] = field(default_factory=list)
    matrix: np.ndarray | None = None  # (N, D) L2-normalized

    def build(self):
        """Pull every distinct product from Neo4j and embed it."""
        with _driver().session() as sess:
            rows = sess.run(
                "MATCH (s:Stock) RETURN s.code AS code, "
                "s.description AS description").data()
        self.codes = [r["code"] for r in rows]
        self.descriptions = [r["description"] or "" for r in rows]

        model = _load_encoder()
        vecs = model.encode(self.descriptions, normalize_embeddings=True,
                            convert_to_numpy=True, show_progress_bar=False)
        self.matrix = vecs.astype(np.float32)
        return self

    def search(self, query: str, top_k: int | None = None) -> list[dict]:
        if self.matrix is None or self.matrix.size == 0:
            return []
        model = _load_encoder()
        qv = model.encode([query], normalize_embeddings=True,
                          convert_to_numpy=True)[0].astype(np.float32)
        scores = self.matrix @ qv                          # cosine (unit vecs)
        k = top_k or config.top_k
        idx = np.argpartition(-scores, min(k, len(scores) - 1))[:k]
        idx = idx[np.argsort(-scores[idx])]
        return [
            {"code": self.codes[i],
             "description": self.descriptions[i],
             "score": float(scores[i])}
            for i in idx
        ]


_encoder = None
def _load_encoder():
    global _encoder
    if _encoder is not None:
        return _encoder
    from sentence_transformers import SentenceTransformer
    _encoder = SentenceTransformer(config.embed_model)
    return _encoder
