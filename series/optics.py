"""Depth-based lens pass, reflective tile floor and deterministic rain."""

from functools import lru_cache
import numpy as np
from PIL import Image


@lru_cache(None)
def target():
    from . import graphics as g

    c = g.g.texture((g.W, g.H), 3)
    depth = g.g.depth_texture((g.W, g.H))
    return g.g.framebuffer([c], depth), depth


def begin(time, night, flash):
    from . import graphics as g

    f, _ = target()
    f.use()
    f.clear(0.08, 0.14, 0.24)
    g.p["clock"].value = time
    g.p["cinema"].value = 1.0
    g.p["exposure"].value = (0.89 if night else 1.2) + flash
    g.p["haze"].value = 0.6 if night else 0.25


@lru_cache(None)
def rain_seeds():
    return np.random.default_rng(6).random((260, 3))


def finish(time, focus, rain, moving, night):
    from . import graphics as g
    import cv2

    cv2.setNumThreads(1)
    f, depth = target()
    a = np.frombuffer(f.read(components=3), np.uint8).reshape(g.H, g.W, 3)[::-1].copy()
    z = np.frombuffer(depth.read(), np.float32).reshape(g.H, g.W)[::-1]
    d = 0.1005 / np.maximum(1.002 - z, 0.001)
    blur = np.clip((np.abs(d - focus) - 1.85) * 0.24, 0, 0.94)
    b = cv2.GaussianBlur(a, (13, 13), 3.1)
    if moving:
        b = cv2.blur(b, (3, 15))
    a = cv2.blendLinear(a, b, 1 - blur, blur)
    bloom = cv2.GaussianBlur(cv2.subtract(a, (176, 158, 144, 0)), (31, 31), 7)
    a = cv2.addWeighted(a, 1.03, bloom, 0.65, 1)
    if rain:
        for px, py, s in rain_seeds():
            x = int((px * 720 - time * 165) % 720)
            y = int((py * 1280 + time * (730 + 680 * s)) % 1280)
            cv2.line(
                a,
                (x, y),
                (x - 4, y + int(13 + 30 * s)),
                (111, 162, 192),
                1,
                cv2.LINE_AA,
            )
    g.f.use()
    g.p["cinema"].value = 0.0
    return Image.fromarray(a)
