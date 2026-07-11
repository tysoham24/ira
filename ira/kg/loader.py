"""Load the KG_dataset.xlsx into Neo4j.

Idempotent on re-run: uses MERGE for entity nodes, and skips Transaction
inserts whose index already exists (constraint handles the race).

Neo4j import is lazy so unit tests can import this module without a
Neo4j driver installed.
"""

from __future__ import annotations

import pandas as pd

from ira.config import config


CONSTRAINTS = [
    "CREATE CONSTRAINT stock_code IF NOT EXISTS FOR (s:Stock) REQUIRE s.code IS UNIQUE",
    "CREATE CONSTRAINT customer_id IF NOT EXISTS FOR (c:Customer) REQUIRE c.id IS UNIQUE",
    "CREATE CONSTRAINT country_name IF NOT EXISTS FOR (co:Country) REQUIRE co.name IS UNIQUE",
    "CREATE CONSTRAINT tx_index IF NOT EXISTS FOR (t:Transaction) REQUIRE t.index IS UNIQUE",
]

LOAD_UNWIND = """
UNWIND $rows AS row
MERGE (s:Stock {code: row.stockCode})
  ON CREATE SET s.description = row.description
MERGE (c:Customer {id: row.customerId})
MERGE (co:Country {name: row.country})
MERGE (t:Transaction {index: row.index})
  ON CREATE SET t.invoiceNumber = row.invoice,
                t.quantity = row.quantity,
                t.price = row.price,
                t.invoiceDate = row.invoiceDate
MERGE (t)-[:CONTAINS]->(s)
MERGE (t)-[:MADE_BY]->(c)
MERGE (c)-[:LOCATED_IN]->(co)
MERGE (s)-[:POPULAR_IN]->(co)
"""


def _driver():
    from neo4j import GraphDatabase  # lazy import
    return GraphDatabase.driver(
        config.neo4j_uri, auth=(config.neo4j_user, config.neo4j_password))


def _normalize(df: pd.DataFrame) -> list[dict]:
    df = df.dropna(axis=1, how="all").dropna(axis=0).reset_index(drop=True)
    rows = []
    for idx, r in df.iterrows():
        d = r.to_dict()
        invoice_date = d.get("Invoice Date") or d.get("InvoiceDate")
        if hasattr(invoice_date, "isoformat"):
            invoice_date = invoice_date.isoformat()
        rows.append({
            "index": int(idx),
            "invoice": str(d.get("Invoice") or d.get("InvoiceNo") or ""),
            "invoiceDate": str(invoice_date or ""),
            "stockCode": str(d.get("Stock Code") or d.get("StockCode") or ""),
            "description": str(d.get("Description") or ""),
            "quantity": int(d.get("Quantity") or 0),
            "price": float(d.get("Price") or d.get("UnitPrice") or 0.0),
            "customerId": str(int(d["Customer ID"])) if "Customer ID" in d
                          else str(d.get("CustomerID") or ""),
            "country": str(d.get("Country") or "Unknown"),
        })
    return rows


def load_excel(path: str, batch: int = 1000) -> dict:
    """Load an Excel export into the KG. Returns simple stats."""
    df = pd.read_excel(path)
    rows = _normalize(df)
    if not rows:
        return {"inserted": 0, "batches": 0}

    driver = _driver()
    with driver.session() as sess:
        for c in CONSTRAINTS:
            sess.run(c)
        batches = 0
        for i in range(0, len(rows), batch):
            sess.run(LOAD_UNWIND, rows=rows[i:i + batch])
            batches += 1
    driver.close()
    return {"inserted": len(rows), "batches": batches}


if __name__ == "__main__":  # pragma: no cover
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", default="data/KG_dataset.xlsx")
    args = ap.parse_args()
    print(load_excel(args.path))
