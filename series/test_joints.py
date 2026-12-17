from unittest import TestCase
from pathlib import Path
from math import cos, sin, radians
from .plan import load, plan
from .joints import angles, seam, split
import numpy as np


class Joints(TestCase):
    def test_cast(self):
        for path in Path("assets/avatars_classic").glob("*/avatar.json"):
            parts = load(path)["parts"]
            for limb in ["Left Arm", "Right Arm", "Left Leg", "Right Leg"]:
                p = parts[limb]
                rings = []
                for side in [1, -1]:
                    v, f, uv = split(p, side)
                    self.assertTrue(f)
                    self.assertTrue(np.all(side * v[:, 1] >= 0))
                    rings.append(
                        set(
                            map(
                                tuple,
                                np.round(np.column_stack((v, uv))[v[:, 1] == 0], 6),
                            )
                        )
                    )
                self.assertTrue(rings[0])
                self.assertEqual(*rings)

    def test_closed(self):
        for a in map(radians, [-105, -40, 0, 40, 105]):
            for z in [-0.5, 0.5]:
                y = seam(a) * z
                self.assertAlmostEqual(y * cos(a) - z * sin(a), -y)
                self.assertAlmostEqual(y * sin(a) + z * cos(a), z)

    def test_direction(self):
        for t in np.arange(0, 6.3, 0.1):
            self.assertGreater(angles("Left Arm", "run", t, 1, 0), 0)
            self.assertLess(angles("Right Leg", "run", t, 1, 0), 0)

    def test_script(self):
        cast = load("series/cast.json")
        b, _ = plan("[elbow_l=85 knee_r=42] นนท์: ทดสอบ", cast)
        self.assertEqual(b[0]["flex"], {"Left Arm": 85, "Right Leg": 42})
        for v in ("nan", "-1", "106"):
            with self.assertRaises(ValueError):
                plan(f"[knee_l={v}] นนท์: ลอง", cast)
