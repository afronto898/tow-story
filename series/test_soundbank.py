import io
import unittest
from zipfile import ZipFile
import numpy as np
import soundfile as sf
from . import soundbank as bank
from .audio import score, RATE, STEP
from .plan import plan, load
from .timeline import schedule


class SoundBank(unittest.TestCase):
    def test_integrity(self):
        data = bank.catalog()
        self.assertEqual(
            data["license"], "https://creativecommons.org/publicdomain/zero/1.0/"
        )
        packs = {}
        for key, info in data["clips"].items():
            self.assertIn(info["group"], data["groups"])
            self.assertIn(info["source"], data["sources"])
            self.assertGreater(info["seconds"], 0)
            self.assertRegex(key, r"^fx[0-9]+_[0-9]+$")
            packs.setdefault(info["pack"], set()).add(bank.member(key, info))
        for pack, paths in packs.items():
            self.assertLess((bank.ROOT / pack).stat().st_size, 25_000_000)
            with ZipFile(bank.ROOT / pack) as z:
                self.assertEqual(set(z.namelist()), paths)
                self.assertIsNone(z.testzip())

    def test_thai(self):
        for alias, key in bank.ALIASES.items():
            self.assertEqual(next(bank.search(alias)), key)
            self.assertEqual(bank.cues(alias), [(key, 0)])
            with sf.SoundFile(io.BytesIO(bank.mp3(key))) as s:
                self.assertEqual(s.samplerate, 44100)
                self.assertAlmostEqual(
                    s.frames / s.samplerate,
                    bank.catalog()["clips"][key]["seconds"],
                    places=3,
                )

    def test_plan(self):
        cast = load("series/cast.json")
        beats, _ = plan(
            "[scene=school sound=กุญแจ+เปิดประตู@0.35] นนท์: ไปกันเถอะ", cast
        )
        self.assertEqual(
            schedule(beats, cast, {})["shots"][0]["sound"], "กุญแจ+เปิดประตู@0.35"
        )
        for invalid in (
            "../a",
            "ซอมบี้@nan",
            "ฝน@-1",
            "door",
            "+ฝน",
            "ฝน@",
            "ฝน@.1",
            "fx0_001",
        ):
            with self.assertRaises(ValueError):
                plan("[scene=school sound=" + invalid + "] นนท์: ไปกันเถอะ", cast)

    def test_timing(self):
        a = np.zeros(RATE)
        bank.layer(a, RATE, "ซอมบี้@0.25+ฝน@0.8")
        self.assertEqual(len(a), RATE)
        self.assertFalse(a[: RATE // 4].any())
        self.assertGreater(np.max(abs(a)), 0.01)
        self.assertAlmostEqual(a[-1], 0)
        with self.assertRaises(ValueError):
            bank.layer(a, RATE, "กระจกแตก@1.1")

    def test_sprint(self):
        b = dict(
            scene="school",
            pose="sprint",
            fx="none",
            sound="หัวใจ+ฝีเท้า@0.5",
            actor_height=0.88,
        )
        a = score(b, np.zeros(RATE))
        self.assertTrue(np.isfinite(a).all())
        self.assertEqual(len(a), STEP * len(b["mouth"]))
        self.assertFalse(any(b["mouth"]))
        self.assertGreater(np.max(np.abs(a)), 0.09)
