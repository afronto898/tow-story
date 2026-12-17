import unittest
from math import cos, sin
from .decor import decorate, panorama
from .plan import SETS, plan, load
from .timeline import camera_for
from .kinematics import stabilized_camera


class Geometry:
    I = None

    def __init__(self):
        self.parts = []

    def box(self, m, x, y, z, w, h, d, c, a=0):
        self.parts.append((x, y, z, w, h, d, c, a))

    orb = box

    def cam(self, x, h, d):
        self.camera = (x, h, d)


class Dressing(unittest.TestCase):
    def test_clearance(self):
        for scene in SETS:
            with self.subTest(scene=scene):
                g = Geometry()
                decorate(g, scene)
                self.assertTrue(g.parts)
                for x, y, z, w, h, d, c, a in g.parts:
                    self.assertGreater(min(w, h, d), 0)
                    inner = abs(x) - (w * abs(cos(a)) + h * abs(sin(a))) / 2
                    self.assertGreaterEqual(inner, 12 if scene == "street" else 5.4)
                    if scene == "market":
                        self.assertGreater(inner, 6.6)
                        self.assertGreater(z - d / 2, -6)
                    self.assertRegex(c, "^[0-9a-f]{6}$")

    def test_unique_sets(self):
        layouts = set()
        for scene in SETS:
            g = Geometry()
            decorate(g, scene)
            layouts.add(tuple(g.parts))
        self.assertEqual(len(layouts), len(SETS))

    def test_pan(self):
        beats, _ = plan(
            "[scene=bedroom camera=pan] นนท์: เงียบจัง", load("series/cast.json")
        )
        self.assertEqual(camera_for(beats[0], "", 0), "pan")
        for scene in SETS:
            g = Geometry()
            xs = []
            for i in range(25):
                d = panorama(g, scene, stabilized_camera(i / 24))
                x, _, distance = g.camera
                self.assertEqual(distance, d)
                self.assertLess(abs(x), d / 3.14)
                xs.append(x)
            self.assertEqual(xs, sorted(xs))
            self.assertAlmostEqual(xs[0], -xs[-1])
            self.assertGreater(xs[-1], 4)
