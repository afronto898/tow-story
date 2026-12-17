"""Original short synth score, foot contacts and practical cues on a shared clock."""

import wave
import numpy as np
from .stunt import DURATION, PICKUP


def score(path):
    sr = 48000
    rng = np.random.default_rng(707)
    samples = round(DURATION * sr)
    bus = np.zeros((samples, 2))
    tau = np.pi * 2

    def add(at, s, pan=0):
        i = round(at * sr)
        if i >= samples:
            return
        s = s[: samples - i]
        bus[i : i + len(s)] += s[:, None] * np.sqrt([1 - pan, 1 + pan])

    def axis(d):
        return np.arange(round(sr * d)) / sr

    def noise(t, w):
        r = rng.normal(size=len(t))
        return np.convolve(r, np.ones(w) / np.sqrt(w), "same")

    def hit(at, vol, pan=0, heavy=1):
        t = axis(0.4)
        thump = np.sin(tau * (68 * t + 0.91 * (1 - np.exp(-70 * t))) / heavy) * np.exp(
            -24 * t
        )
        add(
            at,
            vol
            * (
                thump
                + 0.6 * noise(t, 21) * np.exp(-45 * t)
                + 0.19 * noise(t, 3) * np.exp(-135 * t)
            ),
            pan,
        )

    def sweep(start, d, amp, pan=0):
        t = axis(d)
        add(
            start,
            amp * np.sin(t * np.pi / d) ** 2 * (noise(t, 44) + 0.22 * noise(t, 3)),
            pan,
        )

    def bell(start, pitch, amp):
        t = axis(1.5)
        add(
            start,
            amp
            * sum(
                np.sin(tau * pitch * k * t) * np.exp(-t * k * 3) / k
                for k in (1, 2.02, 3.93)
            )
            * np.minimum(1, t * 120),
            0.21,
        )

    def bass(start, n, d, v):
        t = axis(d)
        phase = tau * 55 * 2 ** (n / 12) * t
        env = np.minimum(1, t * 60) * np.minimum(1, (d - t) * 18)
        add(
            start,
            v
            * env
            * (
                np.sin(phase)
                + 0.43 * np.sin(2 * phase)
                + 0.2 * np.sin(3 * phase + 2 * t)
            ),
        )

    for bar, note in enumerate((0, -2, -5, -7, 0, 3, -5, 0, -2, -5)):
        at = bar * 1.2
        if bar in (4, 5):
            continue
        bass(at, note, 1.18, 0.135)
        for i, k in enumerate((12, 19, 24, 19, 12, 22, 19, 15)):
            b = at + 0.15 * i
            if 2.13 < b < 3.21 or 4.35 < b < 7.42:
                continue
            t = axis(0.24)
            add(
                b,
                0.072
                * np.exp(-15 * t)
                * np.minimum(1, t * 250)
                * np.sin(tau * 110 * 2 ** ((note + k) / 12) * t),
                (-1) ** i * 0.49,
            )
            if i % 2:
                add(b, 0.036 * noise(t, 1) * np.exp(-64 * t))
            if i in (0, 5):
                add(
                    b,
                    0.21
                    * np.sin(tau * (48 * t + 1.2 * (1 - np.exp(-100 * t))))
                    * np.exp(-16 * t),
                )
            if i == 4:
                add(b, 0.096 * np.exp(-20 * t) * noise(t, 5))
    for i in range(8):
        hit(i * 0.3, 0.37, (-1) ** i * 0.24)
        sweep(0.3 * i + 0.13, 0.17, 0.024)
    sweep(1.9, 0.47, 0.117, -0.23)
    sweep(2.37, 1.03, 0.055)
    sweep(3.06, 0.36, 0.13, 0.25)
    for i in range(5):
        hit(3.3 + 0.30 * i, 0.76 if i == 0 else 0.31, (-1) ** i * 0.16)
    sweep(3.99, 0.53, 0.074)
    sweep(4.71, 0.5, 0.042)
    for i, n in enumerate((880, 1108.73, 1318.51, 1760)):
        bell(PICKUP + i * 0.072, n, 0.111 if not i else 0.084)
    bass(5.17, 9, 0.94, 0.09)
    for start in (6.40, 6.66, 7.2):
        hit(start, 0.53, -0.48, 1.34)
    sweep(6.49, 0.39, 0.089, -0.51)
    sweep(7.17, 0.55, 0.163)
    hit(7.46, 0.94, 0, 1.4)
    hit(7.58, 0.65, 0.4, 1.28)
    t = axis(1.63)
    growl = np.sin(tau * 83 * t + 4 * np.sin(32 * t) + 1.4 * np.sin(73 * t))
    add(
        7.54,
        0.14
        * np.sin(t * np.pi / 1.63) ** 0.7
        * (np.tanh(3 * growl) + 0.52 * noise(t, 36)),
        -0.37,
    )
    for i in range(15):
        hit(7.465 + 0.315 * i, 0.29, -0.43, 1.18)
    for i in range(12):
        hit(8.4 + 0.30 * i, 0.39, (-1) ** i * 0.18)
    sweep(8.22, 0.33, 0.11)
    sweep(9.85, 0.39, 0.09, 0.53)
    sweep(11.1, 0.81, 0.069)
    hit(11.71, 0.66, 0, 1.47)
    for d, w in [(0.078, 0.18), (0.164, 0.108), (0.277, 0.057)]:
        n = round(sr * d)
        bus[n:] += bus[:-n, ::-1] * w
    bus[-4800:] *= np.linspace(1, 0, 4800)[:, None]
    with wave.open(str(path), "wb") as f:
        f.setparams((2, 2, sr, 0, "NONE", ""))
        f.writeframes((np.tanh(bus * 1.65) * 29000).astype("<i2").tobytes())
