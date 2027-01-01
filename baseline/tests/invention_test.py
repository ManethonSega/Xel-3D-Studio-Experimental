"""Small search invariants, independent angular targets and invalid inputs."""

import unittest
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "native"))
from architect import graphs, validate, search
from synthesis import vector_search


class Invent(unittest.TestCase):
    def setUp(self):
        self.q = dict(
            input=[45, 40],
            path=[[-90, 45, 20], [0, 65, 40], [90, 45, 60]],
            error=2,
            envelope=[100, 90, 20],
            maxBars=1,
        )

    def test_graphs(self):
        all_graphs = list(graphs(7))
        self.assertGreater(len(all_graphs), 20)
        self.assertEqual(len(all_graphs), len({(g, tuple(e)) for g, _, e in all_graphs}))
        for g, parents, edges in all_graphs:
            self.assertEqual(len(edges), 2 * len(parents) + 1)
            self.assertTrue(all(i < j for i, j in edges))
            self.assertEqual(edges[0], (0, g))

    def test_reject(self):
        for bad in [
            dict(bars=[]),
            dict(mechanism="example"),
            dict(seed=-1),
            dict(gap=0.1),
            dict(path=[[0, 8, 7]] * 3),
            dict(error=float("nan")),
            dict(maxBars=8),
            dict(input=[False, 23]),
            dict(envelope=[5, 99, 10]),
        ]:
            with self.assertRaises(ValueError):
                validate(dict(self.q, **bad))
        with self.assertRaisesRegex(ValueError, "No feasible"):
            search(dict(self.q, error=0.01))

    def test_minimal(self):
        p = np.arange(-30, 31, 5)
        q = dict(
            self.q,
            path=[
                [
                    int(x),
                    45 + 20 * np.cos(np.deg2rad(x)).item(),
                    40 + 20 * np.sin(np.deg2rad(x)).item(),
                ]
                for x in p
            ],
            error=0.1,
        )
        w, a, angles, _ = search(q)
        self.assertEqual(len(a), 1)
        self.assertEqual(len(w[0]["parameters"]), 0)
        self.assertEqual(len(angles), 241)
        self.assertLess(w[0]["peak"], 0.1)

    def test_joint_dimensions(self):
        for dim in [2, 3, 4]:

            def score(v):
                self.assertTrue(all(0 <= x <= 8 and x % 1 == 0 for x in v))
                return sum((x - 4) ** 2 for x in v) + (sum(v) - 4 * dim) ** 2

            self.assertEqual(vector_search(score, [(0, 8, 1)] * dim, (0,) * dim), (4,) * dim)
        with self.assertRaises(ValueError):
            vector_search(score, [(0, 3, 2)] * 2, (0, 0))


if __name__ == "__main__":
    unittest.main()
