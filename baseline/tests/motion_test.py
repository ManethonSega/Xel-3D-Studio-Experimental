"""Numerical and rejection checks independent of the product acceptance fixture."""

import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "native"))
from motion import graph, linkage, validate, evaluate, Limit


class Motion(unittest.TestCase):
    def setUp(self):
        self.parts = ["A", "B", "C", "D"]
        self.r = {
            "mates": [
                dict(kind="coaxial", parts=[a, b], pivot=[v, y, z], axis=[-1, 0, 0])
                for (a, b), (y, z), v in zip(
                    zip(self.parts, self.parts[1:] + ["A"]),
                    [(0, 0), (2, 3), (8, 4), (10, 0)],
                    range(4),
                )
            ]
        }
        self.c = dict(type="fourbar", parts=self.parts, label="Input", range=[-15, 15])

    def test_unequal_in_yz(self):
        solve = linkage(self.r, self.parts, {})
        prev = None
        for a in range(-15, 16):
            mats, frame, error = solve(a)
            self.assertLess(error, 1e-10)
            np.testing.assert_allclose(mats[0] @ [0, 2, 3, 1], mats[1] @ [0, 2, 3, 1], atol=1e-9)
            np.testing.assert_allclose(mats[1] @ [0, 8, 4, 1], mats[2] @ [0, 8, 4, 1], atol=1e-9)
            if prev is not None:
                self.assertLess(abs(prev - frame[1]), 2)
            prev = frame[1]
        self.assertGreater(abs(prev - 15), 0.5)
        with self.assertRaises(Limit):
            solve(120)

    def test_ambiguous(self):
        self.r["mates"].append(dict(self.r["mates"][0], pivot=[0, 5, 0]))
        with self.assertRaisesRegex(ValueError, "unique"):
            linkage(self.r, self.parts, {})

    def test_skew(self):
        self.r["mates"][1]["axis"] = [0, 0, 1]
        with self.assertRaisesRegex(ValueError, "Nonparallel"):
            linkage(self.r, self.parts, {})

    def test_graph(self):
        s = dict(type="slide", axis=[0, 0, 2], parts=["B", "A"], range=[0, 3], label="Rise")
        with self.assertRaisesRegex(ValueError, "Cyclic"):
            graph(self.r, dict(controls=[s, self.c]))
        with self.assertRaisesRegex(ValueError, "Multiple"):
            graph(self.r, dict(controls=[self.c, self.c]))
        with self.assertRaisesRegex(ValueError, "axis"):
            validate(dict(controls=[dict(s, axis=[0] * 3)]), set(self.parts))
        with self.assertRaisesRegex(ValueError, "nested"):
            validate(dict(controls=[dict(s, required=[0, 4])]), set(self.parts))

    def test_combined_contact(self):
        # Two independent translations both pass alone and collide when combined.
        t = np.array([[[0.0, 0.0, 0.0], [1, 0, 0], [0, 1, 0]]])
        meshes = dict(A=t + 20, B=t, C=t + [3, 0, 0])
        r = dict(insertionChecks=0)
        c = dict(
            controls=[
                dict(type="slide", axis=[sign, 0, 0], parts=["A", name], range=[0, 1.5], label=name)
                for name, sign in [("B", 1), ("C", -1)]
            ]
        )
        for s in c["controls"]:
            evaluate(meshes, r, dict(controls=[s]))
        with self.assertRaisesRegex(ValueError, "Combined motion blocked"):
            evaluate(meshes, r, c)


if __name__ == "__main__":
    unittest.main()
