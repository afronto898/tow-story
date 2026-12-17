from pathlib import Path
import subprocess
import numpy as np
import soundfile as sf
from scipy.signal import resample
from .acting import lips

RATE = 24000
from .timeline import FPS

STEP = RATE // FPS


def voice(source, pitch=1):
    data = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(source),
            "-ar",
            str(RATE),
            "-ac",
            "1",
            "-f",
            "f32le",
            "-",
        ]
    )
    a = np.frombuffer(data, "<f4")
    if not len(a):
        raise ValueError("Empty recording")
    return resample(a, round(len(a) / pitch)) if pitch != 1 else a.copy()


def synth(line, person, path, provider):
    if provider == "edge":
        import asyncio, edge_tts

        asyncio.run(
            edge_tts.Communicate(line, person.get("voice", "th-TH-NiwatNeural")).save(
                str(path)
            )
        )
    else:
        from gtts import gTTS

        gTTS(line, lang="th", timeout=20).save(str(path))
    return voice(path, person.get("pitch", 1))


def score(beat, clip):
    pad = 0.98 if beat.get("sound") == "knock" else 0.22
    a = np.pad(clip, (round(pad * RATE), int(0.25 * RATE)))
    a = np.pad(a, (0, -len(a) % STEP))
    beat["mouth"] = lips(a, RATE, FPS)
    x = np.arange(len(a)) / RATE
    a = 0.86 * a / max(0.18, abs(a).max())
    env = np.minimum(1, np.minimum(x, x[-1] - x) * 6)
    base = {"street": 55, "home": 73, "school": 82}.get(beat["scene"], 65)
    a += (
        0.022
        * env
        * (np.sin(6.283 * base * x) + 0.56 * np.sin(6.283 * (base * 1.5 + 0.8) * x))
    )
    if beat["fx"] == "rain":
        a += np.random.default_rng(42).normal(0, 0.012, len(x)) * env
    if beat.get("sound") == "knock":
        for start in [0.03, 0.35, 0.69]:
            u = np.maximum(x - start, 0)
            a += 0.18 * np.exp(-24 * u) * (np.sin(1100 * u) + np.sin(1540 * u))
    if beat.get("sound") == "phone":
        a += 0.056 * np.sin(6.283 * 880 * x) * np.exp(-11 * (x % 0.18)) * (x < 0.54)

    effects = {}

    def insert(start, key):
        if key not in effects:
            effects[key] = voice(Path("assets/sfx") / (key + ".wav"))
        y = effects[key]
        i = int(start * RATE)
        region = a[i : i + len(y)]
        region += y[: len(region)] * 0.12 / max(0.05, abs(y).max())

    if beat["pose"] == "run":
        for start in np.arange(0, x[-1], 0.31):
            insert(start, "step_tile_0")
    if beat.get("sound") == "slam" or beat.get("door") == "close":
        insert(x[-1] * 0.65, "door_close_0")
    return np.tanh(a)
