"""Reciprocal Rank Fusion is small, isolated, and easy to test."""

import unittest

from ira.retrieval.hybrid import _rrf


class TestRRF(unittest.TestCase):
    def test_perfect_overlap(self):
        r = _rrf([["A", "B", "C"], ["A", "B", "C"]])
        codes = [c for c, _ in r]
        self.assertEqual(codes, ["A", "B", "C"])

    def test_disagreement_averages(self):
        # A ranks 1st in one, 3rd in the other → still beats a single-shot #1.
        r = _rrf([["A", "B", "C"], ["C", "B", "A"]])
        codes = [c for c, _ in r]
        self.assertEqual(sorted(codes[:2]), ["A", "C"])  # tie at top
        self.assertEqual(codes[2], "B")

    def test_single_ranking(self):
        r = _rrf([["A", "B", "C"]])
        self.assertEqual([c for c, _ in r], ["A", "B", "C"])

    def test_missing_from_one(self):
        r = _rrf([["A", "B"], ["C", "D"]])
        # A and C both rank #1 in their own list — equal RRF scores.
        codes = [c for c, _ in r]
        self.assertEqual(set(codes[:2]), {"A", "C"})
        self.assertEqual(set(codes[2:]), {"B", "D"})
