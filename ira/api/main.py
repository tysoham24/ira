"""FastAPI service. `uvicorn ira.api.main:app --host 0.0.0.0 --port 8000`."""

from __future__ import annotations

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from ira.api.models import GraphRequest, QueryRequest, QueryResponse
from ira.kg.stats import snapshot as kg_snapshot
from ira.retrieval import graph as graph_mod
from ira.retrieval import hybrid
from ira.retrieval import vector as vec_mod


state: dict = {"index": None}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Build the vector index on first boot. If Neo4j isn't up yet, defer
    # (dashboard will still render, /query will return an error).
    try:
        state["index"] = vec_mod.VectorIndex().build()
    except Exception as exc:
        print(f"[startup] vector index deferred: {exc}")
        state["index"] = vec_mod.VectorIndex()
    yield


app = FastAPI(title="Ira — KG-RAG for retail", version="0.2.0",
              lifespan=lifespan)

app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health():
    return {"ok": True, "version": "0.2.0"}


@app.get("/stats")
def stats():
    try:
        return kg_snapshot()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.post("/query", response_model=QueryResponse)
def query(req: QueryRequest):
    t0 = time.perf_counter()
    try:
        result = hybrid.answer(req.question, vec_index=state["index"],
                               top_k=req.top_k)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    result["latency_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    if not req.include_subgraph:
        result.pop("subgraph", None)
    return result


@app.post("/graph")
def subgraph(req: GraphRequest):
    try:
        return graph_mod.subgraph(
            stocks=req.stocks, customers=req.customers,
            countries=req.countries, hops=req.hops, limit=req.limit)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# Mount the dashboard at /
import os
_DASHBOARD = os.path.join(os.path.dirname(__file__), "..", "..", "dashboard")
if os.path.isdir(_DASHBOARD):
    app.mount("/", StaticFiles(directory=_DASHBOARD, html=True), name="ui")
