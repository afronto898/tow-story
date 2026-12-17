"""Layered procedural music, action cues and radio filtering."""

from functools import lru_cache
import numpy as np
from scipy.signal import butter, sosfilt
from .audio import RATE, voice
from .timeline import FPS


def mix(audio, timeline):
    a = audio.copy()

    @lru_cache(None)
    def fx(key):
        return voice("assets/sfx/" + key + ".wav")

    def hit(t, key, gain):
        i = int(t * RATE)
        w = fx(key)
        y = a[i : i + len(w)]
        y += gain * w[: len(y)] / max(0.04, np.max(abs(w)))

    for s in timeline["shots"]:
        t = s["start"] / FPS
        end = s["end"] / FPS
        seg = a[round(t * RATE) : round(end * RATE)]
        act = s["action"]
        if act in ("transmit", "mimic"):
            if act == "transmit":
                seg[:] = sosfilt(
                    butter(3, [330, 3450], fs=RATE, btype="band", output="sos"), seg
                )
            else:
                for delay, g in [(0.114, 0.32), (0.208, 0.19)]:
                    n = int(RATE * delay)
                    seg[n:] += seg[:-n] * g
        if act == "can":
            for j in range(3):
                hit(
                    t + (end - t) * (0.28 + 0.25 * j),
                    "metal_" + str(j),
                    0.065 + 0.034 * j,
                )
        if act in ("radio", "transmit"):
            hit(t, "ui_glitch_1", 0.092)
        if act == "break":
            hit(t, "metal_heavy_0", 0.23)
        if act == "fall":
            hit(t + 0.4, "hit_soft_2", 0.18)
        if act in ("enter", "turn", "reveal", "listen"):
            hit(t, "whoosh_1", 0.069)
        if act == "transmit":
            continue
        x = np.arange(len(seg)) / RATE
        if act in ("chase", "can", "turn", "listen", "reveal", "shut", "mimic"):
            seg += (
                0.124
                * np.sin(2 * np.pi * (52 * x - 2 * np.exp(-28 * x)))
                * np.exp(-3 * x)
            )
        if act not in ("call", "mimic"):
            env = np.clip(np.minimum(x, end - t - x) * 3, 0, 1)
            base = 73.4 if act not in ("turn", "reveal", "listen") else 65.4
            for j, f in enumerate((base, base * 1.5, base * 2.01, base * 4.23)):
                seg += 0.024 / (j + 1) * env * np.sin(2 * np.pi * x * f + np.sin(4 * x))
        if act in ("hide", "listen"):
            for beat in np.arange(0, end - t, 0.68):
                u = np.maximum(0, x - beat)
                seg += 0.108 * np.sin(380 * u) * np.exp(-22 * u)
    return np.tanh(a)
