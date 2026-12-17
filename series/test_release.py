import io, json, subprocess, sys, tempfile, unittest, unicodedata
from pathlib import Path
from unittest.mock import patch, Mock
from .checks import validate, dependencies
from .plan import plan, load
from .timeline import schedule, frame_order, split_text, subtitles


class Release(unittest.TestCase):
    def setUp(self):
        self.cast = load("series/cast.json")
        self.beats, self.state = plan(
            Path("series/episode.txt").read_text(encoding="utf8"), self.cast
        )

    def test_thai(self):
        text = "พี่นนท์!หนูยังติดอยู่ที่โรงเรียนอย่าเพิ่งเปิดประตูแล้วช่วยบอกแม่ด้วยว่าหนูปลอดภัย"
        parts = split_text(text)
        self.assertEqual("".join(parts), text)
        self.assertGreater(len(parts), 2)
        for part in parts:
            self.assertFalse(unicodedata.category(part[0]).startswith("M"))
            self.assertNotIn(part[-1], "เแโใไ")

    def test_clock(self):
        b, _ = plan("เวลา 09:30", self.cast)
        self.assertEqual(b[0]["text"], "เวลา 09:30")

    def test_choices(self):
        tl = schedule(self.beats, self.cast, {})
        self.assertEqual(
            [s["camera"] for s in tl["shots"]], ["close", "close", "wide", "track"]
        )
        self.assertEqual(tl["shots"][1]["hand_prop"], "phone")
        self.assertEqual(tl["shots"][2]["hand_prop"], "flashlight")
        self.assertIn("assets/sfx/step_tile_0.wav", dependencies(tl))
        self.assertEqual(tl["shots"][-1]["extra"], "dad")

    def test_recorded_fit(self):
        b, s = plan("[take=key mystery=q] นนท์: ใครเคาะประตู? วิ่งหนีเร็ว!", self.cast)
        b[0]["mouth"] = [0] * 126
        tl = schedule(b, self.cast, {}, recorded=True)
        self.assertEqual(s["items"], {"key": "นนท์"})
        self.assertEqual(tl["shots"][0]["sound"], "knock")
        self.assertEqual(tl["shots"][1]["sound"], None)
        self.assertEqual(tl["shots"][1]["camera"], "track")
        self.assertEqual(tl["frames"], 126)
        self.assertIn("00:00:05,000", subtitles(tl))
        self.assertEqual(len(list(frame_order(tl))), 126)
        b[0]["mouth"] = [0] * 3
        with self.assertRaises(ValueError):
            schedule(b, self.cast, {}, recorded=True)

    def test_bad_frame_range(self):
        tl = schedule(self.beats, self.cast, {})
        tl["shots"][1]["start"] += 1
        with self.assertRaises(ValueError):
            list(frame_order(tl))

    def test_model_structure(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "part.obj"
            sets = {"home": [dict(model=str(p), xyz=[0, 0, 0])]}
            p.write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n")
            validate(self.cast, sets)
            p.write_text("v 0 0 0\nf 1 2 4\n")
            with self.assertRaises(ValueError):
                validate(self.cast, sets)

    def test_unknown_owner(self):
        self.state["items"]["key"] = "unknown"
        with self.assertRaises(ValueError):
            plan("มิน: สวัสดี", self.cast, self.state)

    def test_offline(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "dry"
            cmd = [
                sys.executable,
                "-S",
                "-m",
                "series",
                "series/episode.txt",
                str(out),
                "--simulate",
                "--tts",
                "edge",
            ]
            subprocess.run(cmd, check=True)
            self.assertEqual({p.suffix for p in out.iterdir()}, {".json", ".srt"})
            data = load(out / "plan.json")
            self.assertEqual(
                data["timeline"]["frames"], data["simulation"]["frames_checked"]
            )
            self.assertFalse(data["simulation"]["media_written"])
            self.assertIn("door", data["state"]["clues"])
            self.assertEqual(data["version"], "3.0.0")

    def test_mock_export(self):
        from . import director

        b, _ = plan("นนท์: รอก่อน! อย่าเปิดประตู\nมิน: พี่", self.cast)
        for item in b:
            item["mouth"] = [0] * 60
        tl = schedule(b, self.cast, {}, recorded=True)
        with patch.object(director, "frame") as frame, patch.object(
            director.subprocess, "Popen"
        ) as pop:
            proc = pop.return_value.__enter__.return_value
            proc.returncode = 0
            frame.return_value.tobytes.return_value = b""
            director.export(Path("unused"), b, self.cast, {}, tl)
            self.assertEqual(proc.stdin.write.call_count, 120)
            self.assertEqual(frame.return_value.save.call_count, 3)
            self.assertEqual(frame.call_args_list[60].args[2:4], (0, 60))
            proc.returncode = 1
            with self.assertRaises(RuntimeError):
                director.export(Path("unused"), b, self.cast, {}, tl)

    def test_inline_dialogue(self):
        b, s = plan("[scene=home] นนท์: ตอนนี้ 09:30 มิน： ใครเรียกหนู", self.cast)
        self.assertEqual([a["who"] for a in b], ["นนท์", "มิน"])
        self.assertEqual(b[0]["text"], "ตอนนี้ 09:30")

    def test_warning(self):
        b, _ = plan("[camera=close pose=torch] นนท์: ระวัง", self.cast)
        self.assertTrue(schedule(b, self.cast, {})["warnings"])

    def test_cli_success_and_failure(self):
        from . import director, audio, __main__
        import numpy as np

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            audio, "synth", return_value=None
        ), patch.object(audio, "score") as score, patch.object(
            audio.sf, "write"
        ) as writer, patch.object(
            director, "frame"
        ) as frame, patch.object(
            director.subprocess, "Popen"
        ) as pop, patch.object(
            __main__.shutil, "which", return_value="mock"
        ):

            def stub(beat, clip):
                beat["mouth"] = [0] * 64
                return np.zeros(64 * audio.STEP)

            score.side_effect = stub
            frame.return_value.tobytes.return_value = b""
            for status in (0, 1):
                dest = Path(tmp) / str(status)
                proc = pop.return_value.__enter__.return_value
                proc.returncode = status
                with patch.object(
                    sys,
                    "argv",
                    ["series", "series/episode.txt", str(dest), "--tts", "google"],
                ), patch("sys.stdout", new=io.StringIO()):
                    if status:
                        with self.assertRaises(RuntimeError):
                            __main__.main()
                    else:
                        __main__.main()
                self.assertEqual((dest / "state.json").exists(), not status)
                self.assertEqual(load(dest / "plan.json")["timeline"]["frames"], 256)
                self.assertEqual({p.suffix for p in dest.iterdir()}, {".json", ".srt"})
            self.assertEqual(writer.call_count, 2)

    def test_overlapping_captions(self):
        tl = schedule(self.beats, self.cast, {})
        tl["shots"][0]["caption_end"] = tl["shots"][1]["caption_start"] + 1
        with self.assertRaises(ValueError):
            list(frame_order(tl))

    def test_multishot_continuity(self):
        b, state = plan(
            "[scene=home take=key mystery=caller] นนท์: ใครโทรมา? ต้องรีบไปแล้ว!",
            self.cast,
        )
        self.assertEqual(len(schedule(b, self.cast, {})["shots"]), 2)
        _, next_state = plan(
            "[drop=key resolve=caller] นนท์: ผมจำเสียงได้แล้ว", self.cast, state
        )
        self.assertFalse(next_state["items"])
        self.assertFalse(next_state["clues"])
        self.assertIn("caller", state["clues"])
