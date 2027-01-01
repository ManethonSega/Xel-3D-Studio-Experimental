"""Graph growth, reversible branch choice, inclined motion and rejection tests."""

from pathlib import Path
import math
import sys
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "native"))
from spatial import graphs, validate, model, close, frame, search, pins


class Spatial(unittest.TestCase):
    def setUp(self):
        self.q = dict(
            input=[46, 62],
            envelope=[190, 156, 56],
            error=0.6,
            paths=[[[-40, 130, 92, 37], [0, 138, 88, 36], [40, 146, 84, 35]]],
        )

    def test_graph_coverage(self):
        topologies = list(graphs(2, 4))
        self.assertEqual(len(topologies), len(set(topologies)))
        self.assertGreater(len(topologies), len(list(graphs(2, 3))))
        self.assertTrue(any(len(set(tree)) < len(tree) for tree, ports in topologies))
        self.assertTrue(any(len(set(ports)) == 1 for tree, ports in topologies))
        for tree, ports in topologies:
            self.assertEqual(set(tree + ports), set(range(len(tree) + 1)))
            for child, parent in enumerate(tree, 1):
                self.assertLess(parent, child)
        self.assertEqual(len(list(graphs(1, 4))), 3)

    def test_reject(self):
        for bad in [
            dict(tree=[]),
            dict(mechanism="gear"),
            dict(paths=[]),
            dict(paths=[[[0, 55, 55, 35]] * 3]),
            dict(maxGears=5),
            dict(input=[1, 33]),
            dict(seed=-1),
            dict(error=math.inf),
            dict(path=[]),
            dict(paths=[[[-40, 130, 92, 37], [0, 145, 88, 36], [40, 146, 84, 35]]]),
        ]:
            with self.assertRaises(ValueError):
                validate(dict(self.q, **bad))
        with self.assertRaisesRegex(ValueError, "No feasible graph"):
            search(
                dict(
                    self.q,
                    maxGears=2,
                    error=0.01,
                    paths=[
                        [[-40, 130, 92, 37], [-1, 130, 92, 37], [0, 138, 88, 36], [40, 146, 84, 35]]
                    ],
                )
            )

    def test_oblique_and_reverse(self):
        o, u, _, _ = validate(self.q)[0]
        self.assertTrue(np.all(abs(u) > 0.01))
        t = np.arange(-40, 41)
        crank = pins(np.array([73, 75, 0]), 14, 0.4, -1.2, t)
        p, s, L = close(crank, o, u, 40)
        rev, _, _ = close(crank, o, -u, 40)
        self.assertTrue(min(s) > 0 and np.allclose(p, -rev))
        self.assertTrue(np.allclose(np.linalg.norm(o + np.outer(p, u) - crank, axis=1), L))
        self.assertAlmostEqual(np.linalg.det(frame(u)), 1)

    def test_indexing(self):
        teeth = np.array([20, 27, 24, 31])
        for tree, ports in graphs(2, 4):
            n = len(tree) + 1
            points, rates = model([43, 55], tree, teeth[:n], np.arange(n - 1))
            for i, j in enumerate(tree, 1):
                self.assertAlmostEqual(rates[i] * teeth[i], -rates[j] * teeth[j])
                self.assertAlmostEqual(
                    np.linalg.norm(points[i] - points[j]), 0.9 * (teeth[i] + teeth[j])
                )


if __name__ == "__main__":
    unittest.main()
