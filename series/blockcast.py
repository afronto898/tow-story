"""Modular block wardrobe and accessories following the articulated pose."""

from functools import lru_cache
from math import pi, sin
import numpy as np
from . import graphics as g
from .performance import X, Y, Z, T, ARM, FORE, PALM, THIGH, SHIN


@lru_cache(None)
def bevel(w, h, d, edge):
    # Every corner has three points, leaving a broad flat face and a small bevel.
    r = min(edge, min(w, h, d) * 0.34)
    corners = np.array([[x, y, z] for x in [-1, 1] for y in [-1, 1] for z in [-1, 1]])
    pts = np.vstack(
        [corners * (np.array([w, h, d]) * 0.5 - r + axis * r) for axis in np.eye(3)]
    )
    obj = g.trimesh.convex.convex_hull(pts)
    return g.mesh(obj.vertices, obj.faces)


def block(m, x, y, z, w, h, d, col, r=0.05):
    g.draw(bevel(w, h, d, r), m @ T(x, y, z), col)


def glow(m, x, y, z, w, h, d, col):
    old = g.p["surface"].value
    g.p["surface"].value = 2
    g.box(m, x, y, z, w, h, d, col)
    g.p["surface"].value = old


def player(p, t, dead=False, avatar="red", mouth=None):
    g.p["surface"].value = 1
    path, a = g.actor("dad" if dead else avatar)
    shirt = "94b0b6" if dead else "e7283b"
    dark = "344657" if dead else "8e142e"
    pants = "263241" if dead else "203556"
    skin = "84c27e" if dead else "ffcf9f"
    trim = "ffd15b" if dead else "fff4d6"
    sole = "101322" if dead else "e5ecff"
    chest = p.chest()
    block(chest, 0, 0.9, 0, 1.99, 1.93, 1.08, shirt, 0.102)
    block(chest, 0, 0.12, 0, 1.98, 0.24, 1.12, dark)
    if dead:
        block(chest @ Z(0.16 * sin(t * 7)), 0, 1.02, -0.60, 0.24, 1.47, 0.08, "682643")
        block(chest, 0.55, 1.18, -0.55, 0.56, 0.43, 0.07, "53707a")
        for k in range(3):
            g.box(
                chest, -0.66 + 0.11 * k, 0.43, -0.55, 0.057, 0.55, 0.05, "522838", -0.4
            )
    else:
        block(chest, 0, 1, -0.54, 0.072, 1.57, 0.06, "3b2636")
        block(chest, 0, 1.41, -0.594, 0.12, 0.26, 0.09, "ffcd56")
        block(chest, 0.5, 1.31, -0.55, 0.46, 0.38, 0.05, "ffda69")
        for s in (-1, 1):
            block(chest, s * 0.83, 1.15, -0.54, 0.19, 1.36, 0.12, "172942")
            block(chest, s * 0.83, 0.89, -0.62, 0.23, 0.16, 0.05, "95c1cf")
            block(chest, s * 0.44, 0.51, -0.55, 0.68, 0.38, 0.07, "be1a36")
            g.box(chest, s * 0.29, 1.51, -0.62, 0.038, 0.51, 0.044, trim, -s * 0.09)
        bag = chest @ T(0, 1, 0.77) @ X(0.061 * sin(t * 19))
        block(bag, 0, 0, 0, 1.71, 1.8, 0.81, "10233f", 0.135)
        block(bag, 0, -0.29, 0.44, 1.48, 0.82, 0.34, "276199", 0.09)
        block(bag, 0, -0.18, 0.61, 1.34, 0.104, 0.05, "ffad42")
        block(chest, 0, 1.82, 0.23, 2.11, 0.46, 1.46, "ab162b", 0.134)
    head = chest @ T(0, 1.91) @ Y(p.look) @ Z(p.tilt) @ X(p.nod) @ T(0, 0.555)
    g.draw(
        a["parts"]["Head"]["geo"],
        head,
        skin,
        (p.face, mouth, round(p.blink * 5) / 5, p.eyes),
    )
    if dead:
        for s in (-1, 1):
            glow(head, 0.258 * s, 0.008, -0.599, 0.163, 0.096, 0.045, "ff3515")
    for acc in a["accessories"]:
        if acc["part"] == "Head":
            g.draw(
                acc["geo"],
                head,
                acc["tint"],
                path + acc["texture"] if acc["texture"] else None,
            )
    for s in (-1, 1):
        thigh, knee, ankle = p.legs[s].matrices(p.hips() @ T(0.5 * s), THIGH, SHIN)
        block(thigh, 0, -0.39, 0, 0.917, 1.07, 0.911, pants, 0.085)
        block(knee, 0, 0, 0, 0.86, 0.73, 0.79, pants, 0.14)
        block(knee, 0, -0.38, 0, 0.851, 0.90, 0.837, pants, 0.071)
        block(thigh, 0.457 * s, -0.49, 0.01, 0.065, 0.56, 0.67, "364563")
        block(
            ankle,
            0,
            -0.036,
            -0.124,
            0.918,
            0.48,
            1.238,
            "281e2b" if dead else "b62137",
            0.084,
        )
        block(ankle, 0, -0.21, -0.13, 0.94, 0.18, 1.297, sole)
        block(ankle, 0, -0.067, -0.566, 0.92, 0.21, 0.395, sole)
        block(ankle, 0.455 * s, -0.01, -0.14, 0.067, 0.125, 0.518, trim)
        upper, elbow, hand = p.arms[s].matrices(p.shoulder(s), ARM, FORE)
        block(upper, 0, -0.298, 0, 0.886, 1.18, 0.91, shirt, 0.1)
        if not dead:
            block(upper, 0, -0.36, 0, 0.9, 0.163, 0.938, trim)
            block(upper, 0, -0.54, 0, 0.9, 0.058, 0.938, trim)
        block(elbow, 0, 0, 0, 0.803, 0.75, 0.78, dark, 0.175)
        block(elbow, 0, -0.32, 0, 0.804, 0.773, 0.791, shirt, 0.086)
        block(elbow, 0, -0.61, 0, 0.846, 0.219, 0.824, dark)
        block(hand, 0, -PALM, 0, 0.736, 0.565, 0.736, skin, 0.118)
        block(hand, -s * 0.337, -0.21, -0.179, 0.202, 0.339, 0.324, skin)
        if s == 1 and not dead:
            block(elbow, s * 0.416, -0.589, 0, 0.11, 0.357, 0.44, "112439")
            glow(elbow, s * 0.478, -0.59, 0, 0.032, 0.207, 0.296, "10e0fc")
    g.p["surface"].value = 0


def key(m):
    """An oversized brass master key with a faceted bow."""
    for j in range(10):
        a = j * pi / 5
        block(m @ T(0, 0.686) @ Z(a), 0, 0.317, 0, 0.28, 0.151, 0.21, "ffb820", 0.034)
    block(m, 0, -0.191, 0, 0.206, 1.287, 0.205, "ff9d0d")
    for y in (-0.73, -0.46):
        block(m, 0.151, y, 0, 0.49, 0.152, 0.192, "ffc733")
    glow(m, -0.066, -0.211, 0.106, 0.033, 1.16, 0.025, "ffed98")
    glow(m, 0, 1, 0.103, 0.196, 0.042, 0.022, "fff6b1")
