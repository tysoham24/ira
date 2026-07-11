"""KG schema declared in one place — used by the loader, the Cypher
generator's few-shot examples, and the dashboard.

Node types:
    Customer   (id)
    Stock      (code, description)
    Country    (name)
    Transaction (index, invoiceNumber, quantity, price, invoiceDate)

Edges:
    (Transaction)-[:CONTAINS]->(Stock)
    (Transaction)-[:MADE_BY]->(Customer)
    (Customer)-[:LOCATED_IN]->(Country)
    (Stock)-[:POPULAR_IN]->(Country)   -- derived / co-occurrence
"""

SCHEMA_TEXT = """\
Node types:
  Customer(id: string)
  Stock(code: string, description: string)
  Country(name: string)
  Transaction(index: int, invoiceNumber: string, quantity: int, price: float, invoiceDate: string)

Relationships:
  (Transaction)-[:CONTAINS]->(Stock)
  (Transaction)-[:MADE_BY]->(Customer)
  (Customer)-[:LOCATED_IN]->(Country)
  (Stock)-[:POPULAR_IN]->(Country)
"""

FEWSHOT = [
    ("What are the top 5 selling products?",
     "MATCH (t:Transaction)-[:CONTAINS]->(s:Stock) "
     "RETURN s.code AS code, s.description AS description, "
     "SUM(t.quantity) AS units_sold "
     "ORDER BY units_sold DESC LIMIT 5"),
    ("Which country has the most customers?",
     "MATCH (c:Customer)-[:LOCATED_IN]->(co:Country) "
     "RETURN co.name AS country, COUNT(DISTINCT c) AS n "
     "ORDER BY n DESC LIMIT 1"),
    ("How much did customer 17850 spend in total?",
     "MATCH (t:Transaction)-[:MADE_BY]->(c:Customer {id: '17850'}) "
     "RETURN SUM(t.quantity * t.price) AS total"),
    ("What products are popular in France?",
     "MATCH (t:Transaction)-[:CONTAINS]->(s:Stock), "
     "(t)-[:MADE_BY]->(c:Customer)-[:LOCATED_IN]->(co:Country {name: 'France'}) "
     "RETURN s.description AS description, SUM(t.quantity) AS units "
     "ORDER BY units DESC LIMIT 10"),
]
