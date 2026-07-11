"""Cypher generation + guardrail tests.

Uses the mock LLM path (no LiteLLM installed → deterministic templates),
so these run in CI without a model."""

import unittest

from ira.config import guardrail_check_cypher
from ira.retrieval.cypher import _ensure_limit, _sanitize, generate


class TestGuardrail(unittest.TestCase):
    def test_read_query_ok(self):
        guardrail_check_cypher("MATCH (s:Stock) RETURN s.code LIMIT 10")

    def test_reject_create(self):
        with self.assertRaises(ValueError):
            guardrail_check_cypher("CREATE (s:Stock {code: 'x'}) RETURN s")

    def test_reject_delete(self):
        with self.assertRaises(ValueError):
            guardrail_check_cypher(
                "MATCH (s:Stock {code: 'x'}) DETACH DELETE s")

    def test_reject_set(self):
        with self.assertRaises(ValueError):
            guardrail_check_cypher(
                "MATCH (s:Stock {code: 'x'}) SET s.description = 'x' RETURN s")

    def test_reject_call_db(self):
        with self.assertRaises(ValueError):
            guardrail_check_cypher("CALL db.constraints() YIELD * RETURN *")

    def test_reject_no_match(self):
        with self.assertRaises(ValueError):
            guardrail_check_cypher("SET x = 1")


class TestSanitizer(unittest.TestCase):
    def test_strips_fence(self):
        self.assertEqual(_sanitize("```cypher\nMATCH (s) RETURN s\n```"),
                         "MATCH (s) RETURN s")

    def test_strips_plain_fence(self):
        self.assertEqual(_sanitize("```\nMATCH x RETURN x\n```"),
                         "MATCH x RETURN x")

    def test_ensure_limit_adds(self):
        out = _ensure_limit("MATCH (s) RETURN s", 20)
        self.assertIn("LIMIT 20", out)

    def test_ensure_limit_preserves(self):
        c = "MATCH (s) RETURN s LIMIT 5"
        self.assertEqual(_ensure_limit(c, 20), c)


class TestGeneration(unittest.TestCase):
    def test_top_products_hits_stock(self):
        # Mock LLM path returns the top-products template.
        c = generate("What are the top selling products?")
        self.assertIn("Stock", c)
        self.assertIn("LIMIT", c.upper())
        guardrail_check_cypher(c)

    def test_country_query_hits_country(self):
        c = generate("Which country has the most customers?")
        self.assertIn("Country", c)
        guardrail_check_cypher(c)


if __name__ == "__main__":
    unittest.main()
