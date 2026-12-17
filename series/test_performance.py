"""World-space checks independent of OpenGL and FFmpeg."""

import unittest
import numpy as np
from . import stunt, lens
from .performance import sprint, T, SOLE
from .plan import plan, load
from .timeline import schedule
from .screenplay import direct


class Performance(unittest.TestCase):
    def test_contact(self):
        for step in range(6):
            for dt in np.linspace(-0.18, 0.18, 21):
                beat = step + dt
                p = sprint(beat, 2.4 * beat, lambda n: 2.4 * n)
                p.z = 2.4 * beat
                side = 1 if step % 2 == 0 else -1
                np.testing.assert_allclose(
                    p.ankle(side)[:3, 3], [-0.5 * side, SOLE, step * 2.4], atol=1e-8
                )

    def test_floor(self):
        for n in range(720):
            t = n / 60
            poses = [stunt.hero(t)]
            if t >= 7.06:
                poses.append(stunt.infected(t))
            for p in poses:
                for s in (-1, 1):
                    shoe = p.ankle(s)
                    for end in (-0.78, 0.52):
                        self.assertGreaterEqual(
                            (shoe @ T(0, -SOLE, end))[1, 3], -1e-6, (n, s)
                        )

    def test_cut_continuity(self):
        for t in (2.1, 3.3, 4.5, stunt.PICKUP, 8.4):
            a, b = stunt.hero(t - 1e-7), stunt.hero(t + 1e-7)
            for s in (-1, 1):
                np.testing.assert_allclose(a.ankle(s), b.ankle(s), atol=1e-5)
                np.testing.assert_allclose(a.hand(s), b.hand(s), atol=1e-5)

    def test_turn_support(self):
        for s, a, b in [(-1, 6.6, 7.12), (1, 7.96, 8.4)]:
            foot = stunt.hero(a).ankle(s)
            for t in np.linspace(a, b, 30):
                np.testing.assert_allclose(
                    stunt.hero(t).ankle(s)[:3, 3], foot[:3, 3], atol=1e-7
                )

    def test_hand_and_hurdle(self):
        p = stunt.hero(stunt.PICKUP)
        np.testing.assert_allclose(p.hand(1)[:3, 3], stunt.KEY, atol=1e-7)
        for t in np.linspace(2.1, 3.3, 145):
            for s in (-1, 1):
                shoe = stunt.hero(t).ankle(s)
                for x in (-0.47, 0.47):
                    for z in np.linspace(-0.78, 0.52, 9):
                        a, y, _, _ = shoe @ [x, -SOLE, z, 1]
                        if abs(a - stunt.BENCH) < 0.81:
                            self.assertGreater(y, 1.67)

    def test_framing(self):
        for n in range(720):
            t = n / 60
            p = stunt.hero(t)
            cam = stunt.camera(t, p)
            subject = stunt.infected(t) if 7.06 <= t < 8.37 else p
            head = (subject.chest() @ T(0, 2.46))[:3, 3]
            self.assertLess(max(abs(cam.project(head))), 0.85)
            if 4.63 <= t < 5.53:
                self.assertLess(max(abs(cam.project(p.hand(1)[:3, 3]))), 0.9)

    def test_script(self):
        cast = load("series/cast.json")
        for name in lens.PRESETS:
            beats, _ = plan(
                f"[scene=school pose=sprint camera={name}] นนท์: วิ่งหนีซอมบี้", cast
            )
            tl = schedule(beats, cast, {})
            direct(beats, tl)
            shot = tl["shots"][0]
            self.assertEqual(shot["lens"], name)
            self.assertEqual(shot["action"], "sprint")
            for height in (0.65, 1, 1.3):
                for u in np.linspace(0, 1, 11):
                    cam = lens.preset(name, -0.5, 3 * u, height, u)
                    self.assertLess(
                        max(abs(cam.project((-0.5, 4.4 * height, 3 * u)))), 0.8
                    )
