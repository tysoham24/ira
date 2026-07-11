"""Subgraph extraction around an anchor set of entities.

Given a seed of Stock codes, Customer ids, or Country names, expand
outward `hops` steps and return the induced subgraph — this is the
"context" the LLM sees to answer follow-up questions."""

from __future__ import annotations

from ira.config import config
from ira.kg.loader import _driver


NEIGHBOURHOOD = """\
MATCH (n)
WHERE (n:Stock AND n.code IN $stocks)
   OR (n:Customer AND n.id IN $customers)
   OR (n:Country AND n.name IN $countries)
CALL {
  WITH n
  MATCH path=(n)-[*1..$hops]-(m)
  RETURN path
  LIMIT $limit
}
RETURN path
"""

def subgraph(stocks: list[str] | None = None,
             customers: list[str] | None = None,
             countries: list[str] | None = None,
             hops: int | None = None,
             limit: int = 200) -> dict:
    """Return {"nodes": [...], "edges": [...]} for the induced subgraph."""
    hops = hops or config.graph_hops
    # Neo4j doesn't parameterise variable-length; interpolate hops safely.
    query = NEIGHBOURHOOD.replace("$hops", str(int(hops)))
    with _driver().session() as sess:
        result = sess.run(query,
                          stocks=stocks or [],
                          customers=customers or [],
                          countries=countries or [],
                          limit=limit)
        nodes: dict[str, dict] = {}
        edges: list[dict] = []
        for record in result:
            path = record["path"]
            for node in path.nodes:
                nid = node.element_id
                if nid not in nodes:
                    nodes[nid] = {"id": nid, "labels": list(node.labels),
                                  "props": dict(node)}
            for rel in path.relationships:
                edges.append({
                    "source": rel.start_node.element_id,
                    "target": rel.end_node.element_id,
                    "type": rel.type,
                })
    return {"nodes": list(nodes.values()), "edges": edges}
