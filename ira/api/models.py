"""Pydantic request/response models."""

from typing import Any
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)
    top_k: int | None = None
    include_subgraph: bool = True


class RankedHit(BaseModel):
    code: str
    score: float


class QueryResponse(BaseModel):
    question: str
    cypher: str | None = None
    cypher_rows: list[dict[str, Any]] = []
    vector_hits: list[dict[str, Any]] = []
    fused: list[RankedHit] = []
    subgraph: dict[str, Any] | None = None
    latency_ms: float = 0.0


class GraphRequest(BaseModel):
    stocks: list[str] = []
    customers: list[str] = []
    countries: list[str] = []
    hops: int = 2
    limit: int = 200
