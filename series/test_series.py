import unittest
from pathlib import Path
import numpy as np
from .plan import load, plan
from .acting import lips
from .audio import score, STEP


class Episodes(unittest.TestCase):
    def setUp(self):
        self.cast = load("series/cast.json")
        self.beats, self.state = plan(
            Path("series/episode.txt").read_text(encoding="utf8"), self.cast
        )

    def test_reuse(self):
        b, _ = plan("มิน: ช่วยหนูด้วย", self.cast, self.state)
        self.assertEqual((b[0]["scene"], b[0]["pose"]), ("school", "shield"))

    def test_cut(self):
        with self.assertRaisesRegex(ValueError, "Continuity"):
            plan("มิน: กลับบ้าน", self.cast, self.state)
        b, _ = plan("[cut=yes] มิน: กลับบ้าน", self.cast, self.state)
        self.assertEqual(b[0]["scene"], "home")

    def test_recast(self):
        self.cast["มิน"] = dict(self.cast["มิน"], avatar="lily")
        with self.assertRaisesRegex(ValueError, "changed cast"):
            plan("นนท์: เฮ้", self.cast, self.state)

    def test_invalid(self):
        for line in ["[pose=xyz] นนท์: ลอง", "ใคร: ดี", "[scene=xyz] มิน: ดี", ""]:
            with self.assertRaises(ValueError):
                plan(line, self.cast)

    def test_motion(self):
        self.assertEqual(lips(np.repeat([0.0, 0.3, 1.0], 1000), 24000, 24), [0, 1, 2])

    def test_alignment(self):
        b = self.beats[0]
        y = score(b, np.ones(22121) * 0.22)
        self.assertEqual(len(y), STEP * len(b["mouth"]))
        self.assertFalse(any(b["mouth"][:22]))
        self.assertTrue(any(b["mouth"]))

    def test_scene(self):
        b, _ = plan("วิ่งหนีซอมบี้บนถนนกลางฝน", self.cast)
        self.assertEqual(
            [b[0][k] for k in ["pose", "zombie", "scene", "fx"]],
            ["run", "yes", "street", "rain"],
        )

    def test_story_memory(self):
        b, s = plan(
            "[drop=flashlight resolve=door door=open] นนท์: ผมรู้แล้วว่าใครเคาะ\nนนท์: มองออกไป",
            self.cast,
            self.state,
        )
        self.assertEqual(b[-1]["door"], "opened")
        self.assertEqual(s["clues"], {})
        self.assertEqual(s["items"], {})
        self.assertIn("door", self.state["clues"])
        self.assertEqual(self.state["items"]["flashlight"], "นนท์")

    def test_bad_cues(self):
        for tag in [
            "drop=flashlight",
            "take=flashlight",
            "resolve=unknown",
            "face=unknown",
            "scene=school door=open",
            "zombie=maybe",
            "pose=wave pose=run",
        ]:
            with self.assertRaises(ValueError):
                plan(f"[{tag}] มิน: ลอง", self.cast, self.state)

    def test_props(self):
        from .checks import validate

        validate(self.cast, {"home": [dict(model="flashlight", xyz=[1, 2, 3])]})
        for model in ["bad.fbx", "missing.obj"]:
            with self.assertRaises(ValueError):
                validate({}, dict(home=[dict(model=model, xyz=[0, 0, 0])]))

    def test_cli_dry(self):
        import subprocess, sys, tempfile

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "episode"
            subprocess.run(
                [sys.executable, "-S", "-m", "series", "series/episode.txt", out],
                check=True,
            )
            self.assertEqual(
                sorted(p.name for p in out.iterdir()), ["plan.json", "state.json"]
            )
            self.assertEqual(load(out / "state.json"), self.state)

    def test_controlled_cut(self):
        first = plan("[scene=home door=open] นนท์: ใครอยู่ข้างนอก", self.cast)[1]
        b, _ = plan("นนท์: เงียบมาก", self.cast, first)
        self.assertEqual(b[0]["door"], "opened")
