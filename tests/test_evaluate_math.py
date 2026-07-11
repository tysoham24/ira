"""Evaluation math is arithmetic — test the arithmetic directly."""

import unittest

from ira.evaluate import _mrr, _p_at_k, _percentile, _r_at_k


class TestEvalMath(unittest.TestCase):
    def test_p_at_k(self):
        self.assertEqual(_p_at_k(["A", "B", "C"], {"A", "C", "X"}, 3),
                         2 / 3)
        self.assertEqual(_p_at_k([], {"A"}, 5), 0.0)

    def test_r_at_k(self):
        self.assertEqual(_r_at_k(["A", "B", "C"], {"A", "C", "X"}, 3),
                         2 / 3)
        self.assertEqual(_r_at_k(["A"], set(), 5), 0.0)

    def test_mrr(self):
        self.assertEqual(_mrr(["A", "B", "C"], {"C"}), 1 / 3)
        self.assertEqual(_mrr(["A"], {"A"}), 1.0)
        self.assertEqual(_mrr(["A"], {"X"}), 0.0)

    def test_percentile(self):
        self.assertEqual(_percentile([10, 20, 30, 40, 50], 0.0), 10)
        self.assertEqual(_percentile([10, 20, 30, 40, 50], 0.99), 50)
        self.assertEqual(_percentile([], 0.5), 0.0)
