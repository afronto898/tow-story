import unittest
from pathlib import Path
from .behavior import trajectory, Walker, step, roll, fragments
from .motion import gaze, visemes
from .screenplay import adapt, direct, preflight
from .locations import route
from .timeline import schedule
from .plan import load, plan


class Cinema(unittest.TestCase):
    def make(self, text):
        cast = load("series/cast.json")
        beats, state = plan(adapt(text, cast), cast)
        return direct(beats, schedule(beats, cast, {}))

    def test_prompt(self):
        d = self.make(
            "นนท์วิ่งหนีซอมบี้กลางสายฝน เข้าไปหลบในร้านสะดวกซื้อ หอบเหนื่อย แล้วพบว่ามีบางอย่างอยู่หลังชั้นวางของ"
        )
        self.assertEqual(
            [s["action"] for s in d["shots"]], ["chase", "enter", "hide", "listen"]
        )

    def test_market(self):
        d = self.make(Path("series/market.txt").read_text(encoding="utf8"))
        self.assertEqual(d["frames"], d["checks"]["frame_count"])
        self.assertIn("transmit", [s["action"] for s in d["shots"]])
        self.assertEqual(d["shots"][-1]["lens"], "push-in")

    def test_dialogue(self):
        self.assertEqual(
            self.make("[scene=market partner=มิน] นนท์: อย่าไป")["shots"][0]["lens"],
            "two-shot",
        )

    def test_spacing(self):
        d = self.make("วิ่งหนี")
        group = d["shots"][0]["path"][0]
        group[1] = group[0]
        with self.assertRaises(ValueError):
            preflight(d)

    def test_motion(self):
        self.assertEqual(visemes("มูา", [2, 2, 2]), [0, 3, 2])
        self.assertGreater(gaze(0.14, 1)[1], gaze(0.14, 1)[0])
        self.assertLess(roll(1)[0], roll(0.79)[0])
        self.assertTrue(all(y >= 0 for _, y, _ in fragments(2)))

    def test_navigation(self):
        self.assertEqual(
            route("kitchen", "market"), ["kitchen", "home", "street", "market"]
        )
        p = Walker(0, 0)
        for i in range(20):
            step([p], 1 / 24, (0, 8), [(0, 2, 1, 0.3)], noise=(0, 7, 10))
        self.assertGreater(p.alert, 0)
        self.assertLess(p.z, 0.31)
        self.assertNotEqual(trajectory(50, True)[0], trajectory(50, True)[-1])
