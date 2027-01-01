"""Numerical tests for graph growth, new goals, pin contact and rejection."""

import unittest
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "native"))
from camdrive import graphs, validate, search, follow, groove, turn2, PIN, SLOT


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.q = dict(
            input=[100, 93, 36],
            axis=[-0.8, -0.6, 0],
            envelope=[237, 191, 134],
            error=0.26,
            seed=52,
            paths=[
                [[-48, 184, 99, 94], [-17, 188, 100, 95], [0, 188, 100, 95], [60, 192, 101, 96]]
            ],
        )

    def test_graph_growth(self):
        self.assertEqual([len(list(graphs(n))) for n in (1, 2, 3, 4)], [1, 2, 5, 15])

    def test_invalid_inputs(self):
        for bad in [
            dict(input=[78, 80]),
            dict(axis=[1, 1, 0]),
            dict(axis=[0, 0, 1]),
            dict(axis=[False, -1, 0]),
            dict(input=[42, 56, 36]),
            dict(input=[130, 99, 22]),
            dict(teeth=[20, 21]),
            dict(frames=[]),
            dict(paths=[]),
            dict(paths=[[[0, 99, 98, 98], [10, 102, 93, 99], [30, 113, 99, 98]]]),
        ]:
            with self.assertRaises(ValueError):
                validate(dict(self.q, **bad))

    def test_fresh_goal_and_reversal(self):
        best, logs, t = search(self.q)
        self.assertGreater(logs[0]["within"], 0)
        self.assertGreater(len(set(x["teeth"] for x in best)), 1)
        other, _, _ = search(
            dict(
                self.q,
                paths=[[[a, 376 - x, 200 - y, 190 - z] for a, x, y, z in self.q["paths"][0]]],
            )
        )
        self.assertFalse(np.allclose(best[0]["combo"][0]["slot"], other[0]["combo"][0]["slot"]))
        self.assertEqual(best[0]["teeth"], search(self.q)[0][0]["teeth"])

    def test_forward_solve_from_independent_walls(self):
        # Concentric arcs imply zero follower motion, even with a biased starting guess.
        p = np.array([25.0, -48.0])
        f = np.array([0.0, 48.0])
        phase = np.linspace(-0.75, 0.75, 81)
        walls = [turn2([25.0 + s * SLOT, 0], np.linspace(-1, 1, 801)) for s in (-1, 1)]
        a, b, c, g = follow(walls, p, f, phase, np.full_like(phase, 0.003))
        self.assertLess(float(max(abs(a))), 1e-5)
        self.assertAlmostEqual(g, SLOT - PIN, places=4)
        self.assertTrue(np.all(b * c < 0))
        with self.assertRaises(ValueError):
            follow([walls[0], walls[0]], p, f, phase, 0 * phase)
        self.assertIsNone(groove(p, f, 0 * phase, phase, 0))


if __name__ == "__main__":
    unittest.main()
