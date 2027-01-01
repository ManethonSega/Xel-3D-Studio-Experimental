"""Non-product objectives, alternate dimensions and rejection paths."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "native"))
from motion import Limit
from synthesis import measure, objective, search


class Synthesis(unittest.TestCase):
    def setUp(self):
        self.ctrl = dict(
            parts=["Stand", "Alpha", "Bar", "Beta"], type="fourbar", range=[-18, 18], label="Input"
        )
        self.q = dict(
            kinematics=dict(controls=[self.ctrl]),
            synthesis=dict(control=0, concurrent=list("WXYZ")),
            connections=dict(
                sites=[
                    dict(base=base, member=name, travel=360, origin=[3, y, x], axis="+Z")
                    for name, base, y, x in zip(
                        "WXYZ",
                        ["Alpha", "Beta", "Stand", "Stand"],
                        [10, 10, -90, -90],
                        [32, -32, 32, -32],
                    )
                ]
            ),
        )
        self.info = dict(axis=[1, 0, 0], pivots=[[0, 10, 20], [0, 35, 20], [0, 10, -20]])

    def geometry(self, k):
        pairs = zip(["Stand", "Alpha", "Bar", "Beta"], ["Alpha", "Bar", "Beta", "Stand"])
        return dict(
            mates=[
                dict(parts=[a, b], kind="coaxial", axis=[1, 0, 0], pivot=[4, y, z])
                for (a, b), (y, z) in zip(pairs, [(10, 20), (35, 20 + k), (35, -20 - k), (10, -20)])
            ]
        )

    def test_different_spacing_and_direction(self):
        def loss(k):
            try:
                return measure(self.q, self.geometry(k))["peak"]
            except Limit:
                return math.inf

        x = search(loss, 0, 20, 0.1)
        self.assertLess(loss(x), loss(0) / 10)
        self.assertGreater(x, 7)
        for s in self.q["connections"]["sites"][2:]:
            s["origin"][1] -= 170
        y = search(loss, 0, 20, 0.1)
        self.assertLess(y, x)
        self.assertLess(loss(y), loss(0) / 10)

    def test_arbitrary_curve(self):
        # Specify a general linkage curve, with no connector or axle data.
        self.q.pop("connections")
        self.q["synthesis"] = dict(control=0, targets=[[-18, -18], [0, 0], [18, 18]])

        def loss(k):
            return measure(self.q, self.geometry(k))["peak"]

        self.assertAlmostEqual(search(loss, -3, 7, 0.01), 0, places=4)
        self.q["synthesis"]["targets"] = [[-18, -16], [0, 0], [18, 20]]
        self.assertLess(search(loss, -6, 7, 0.05), 0)

    def test_invalid_targets(self):
        for rows in (
            [[0, 0], [8, 3], [20, 10]],
            [[-18, 0], [0, 4], [18, 5]],
            [[-18, -18], [0, 0], [0, 0], [18, 18]],
        ):
            self.q["synthesis"] = dict(control=0, targets=rows)
            with self.assertRaisesRegex(ValueError, "Targets"):
                objective(self.q, self.ctrl, self.info)

    def test_incompatible_sites(self):
        for key, value in [("axis", "+Y"), ("travel", 0), ("origin", [0, -80, 30])]:
            self.setUp()
            self.q["connections"]["sites"][2][key] = value
            with self.assertRaises(ValueError):
                objective(self.q, self.ctrl, self.info)

    def test_no_solution(self):
        with self.assertRaisesRegex(ValueError, "No feasible"):
            search(lambda k: math.inf, 0, 2, 0.1)
        with self.assertRaisesRegex(ValueError, "increments"):
            search(lambda k: k, 0, 10, 0.3)


if __name__ == "__main__":
    unittest.main()
