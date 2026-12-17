"""Evaluate joint matrices without drawing frames or synthesizing speech."""

import unittest
from math import sin, cos, pi
from unittest.mock import patch
import numpy as np
from . import kinematics as ik
from .joints import segments
from .plan import load
from pathlib import Path


class Motion(unittest.TestCase):
    def test_feet(self):
        for length in (0, 0.3, 3, 6, 6.5, 10):
            prev = {}
            for i in range(601):
                u = i / 600
                feet = ik.stride(length, u)[0]
                hip, angles, *_ = ik.legs(length, u)
                for s, a in angles.items():
                    z = (
                        length * ik.travel(u)
                        + sin(a.base)
                        + ik.DISTAL * sin(a.base + a.hinge)
                    )
                    y = (
                        hip
                        - cos(a.base)
                        - ik.DISTAL * cos(a.base + a.hinge)
                        - (1 - ik.DISTAL)
                    )
                    self.assertAlmostEqual(y, feet[s].lift)
                    self.assertAlmostEqual(a.base + a.hinge + a.tip, 0)
                    if feet[s].grounded:
                        if s in prev:
                            self.assertAlmostEqual(z, prev[s])
                        prev[s] = z
                    else:
                        prev.pop(s, None)

    def test_arm_limits(self):
        for v in [(0, 0, 0), (9, 3, 7), (-1, 0.15, -1)]:
            yaw, a = ik.arm(v)
            self.assertTrue(np.isfinite([yaw, a.hinge, a.base]).all())
            self.assertLessEqual(a.hinge, 105 * pi / 180 + 1e-9)
        self.assertGreater(ik.arm((9, 3, 7))[1].error, 0)

    def test_seams(self):
        for path in Path("assets/avatars_classic").glob("*/avatar.json"):
            for name, b in load(path)["parts"].items():
                if not name.endswith(("Arm", "Leg")):
                    continue
                chunks = segments(b)

                def ring(i, y):
                    v, f, uv = chunks[i]
                    return set(
                        map(tuple, np.round(np.column_stack((v, uv))[v[:, 1] == y], 6))
                    )

                for i, y in enumerate([0, -ik.DISTAL]):
                    self.assertTrue(ring(i, y))
                    self.assertEqual(ring(i, y), ring(i + 1, y))

    def test_blink(self):
        self.assertEqual(ik.blink_amount(0.065), 1)
        self.assertEqual(ik.blink_amount(0.2), 0)

    def test_contact_matrices(self):
        from . import graphics as g

        parts = g.actor("red")[1]["parts"]
        matrices = {}

        def capture(obj, m, *args):
            matrices[id(obj)] = m

        def end(key, y):
            return (matrices[id(parts[key]["segments"][2])] @ np.array([0, y, 0, 1]))[
                :3
            ]

        with patch.object(g, "draw", capture), patch.object(g, "t", 0, create=True):
            for h in (0.65, 0.88, 1, 1.06, 1.3):
                for i in range(41):
                    u = i / 40
                    g.t = 2 * u
                    for scene in ("home", "market"):
                        x, z, side, target = ik.door_pose(scene, u, h)
                        g.kid(
                            "red",
                            x,
                            mode="reach",
                            yaw=pi,
                            z=z,
                            scale=h,
                            grip=(side, target),
                        )
                        np.testing.assert_allclose(
                            end("Right Arm" if side == 1 else "Left Arm", -ik.PALM),
                            target,
                            atol=1e-8,
                        )
                    g.kid(
                        "red",
                        0,
                        mode="run",
                        scale=h,
                        z=6 * ik.travel(u),
                        distance=6,
                        progress=u,
                        waist=0.4,
                    )
                    for side, f in ik.stride(6 / h, u)[0].items():
                        actual = end("Right Leg" if side == 1 else "Left Leg", -1)
                        np.testing.assert_allclose(
                            actual,
                            [
                                -side * 0.5 * h,
                                f.lift * h,
                                6 * ik.travel(u) + h * f.offset,
                            ],
                            atol=1e-8,
                        )

    def test_script_controls(self):
        from .plan import plan

        cast = load("series/cast.json")
        beats, _ = plan("[waist=20 wrist_r=-15 ankle_l=10] นนท์: ลอง", cast)
        self.assertEqual(beats[0]["flex"], dict(waist=20, wrist_r=-15, ankle_l=10))
        for tag in ("waist=46", "ankle_l=31", "wrist_r=nan", "wrist_l=-46"):
            with self.assertRaises(ValueError):
                plan(f"[{tag}] นนท์: ลอง", cast)

    def test_easing(self):
        self.assertEqual([ik.transition(u) for u in (0, 0.5, 1)], [0, 1, 0])
        for func in (ik.travel, ik.stabilized_camera):
            samples = np.array([func(i / 1000) for i in range(1001)])
            self.assertTrue(np.all(np.diff(samples) >= 0))
            self.assertLess(max(np.diff(samples)[[0, -1]]), 1e-5)
