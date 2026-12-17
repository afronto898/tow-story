"""Midnight school set, action lighting, door rig and moving insert."""

from math import cos, sin, pi
import numpy as np
from . import graphics as g, stunt
from .performance import T, X, Y, Z, pulse, ramp, keys
from .blockcast import block, glow, player, key
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont


@lru_cache(None)
def sign_texture(text):
    im = Image.new("RGB", (512, 128), "#08233f")
    draw = ImageDraw.Draw(im)
    font = ImageFont.truetype(
        "/usr/share/fonts/truetype/noto/NotoSansThai-Bold.ttf", 82
    )
    draw.text((256, 63), text, font=font, anchor="mm", fill="white")
    tex = g.g.texture(im.size, 3, im.tobytes())
    tex.build_mipmaps()
    quad = g.mesh(
        np.array([[-0.5, -0.5, 0], [0.5, -0.5, 0], [0.5, 0.5, 0], [-0.5, 0.5, 0]]),
        [[0, 1, 2], [0, 2, 3]],
        [[0, 1], [1, 1], [1, 0], [0, 0]],
    )
    return quad, tex


def sign(m, text):
    quad, tex = sign_texture(text)
    g.p["surface"].value = 2
    g.draw(quad, m, "ffffff", tex)
    g.p["surface"].value = 0


def school(t, p):
    b = g.box
    I = g.I
    b(I, 0, -0.12, 0, 132, 0.24, 112, "315c78")
    b(I, 0, 11, 0, 130, 0.2, 110, "132747")
    b(I, 0, 4, -17, 105, 20, 0.42, "1a394e")
    for j in range(-7, 6):
        x = j * 8
        if abs(x - p.x) > 39:
            continue
        b(I, x, 10.85, -0.25, 1.65, 0.2, 7.4, "18324c")
        glow(I, x, 10.69, -0.25, 1.34, 0.14, 6.9, "a8f2ff")
        b(I, x, 9, -5.98, 7.97, 4, 0.5, "185274")
        for dx in (-3, -1, 1, 3):
            glow(I, x + dx, 8.79, -5.62, 1.86, 2.14, 0.14, "2878a2")
            b(I, x + dx, 8.74, -5.48, 1.92, 0.095, 0.13, "10415c")
        b(I, x, 7.47, -5.28, 8, 0.29, 0.91, "20354b")
        if j == -1:
            continue
        for k in range(4):
            a = x - 3 + 2 * k
            if -7 < a < 0:
                continue
            locker(I, a, j + k)
    # Door side jambs and back passage.
    b(I, -9.5, 3.67, -5.9, 4.99, 7.34, 0.45, "355573")
    for x in (-11, -9):
        locker(I, x, 1)
    for s in (-1, 1):
        b(I, stunt.DOOR + 3.4 * s, 3.7, -5.43, 0.43, 7.4, 1.05, "123248")
        b(I, stunt.DOOR + s * 3.74, 4, -11, 0.26, 9, 10, "304155")
        for j in range(3):
            glow(I, stunt.DOOR + 3.56 * s, 4, -7 - 4 * j, 0.18, 6.8, 0.2, "ff7623")
        opening = keys(
            t, (7.35, 0), (7.56, 1.83), (7.79, 1.36), (8.12, 1.62), (8.5, 1.55)
        )
        door = T(stunt.DOOR + s * 3.22, 0, -5.49) @ Y(s * opening) @ T(-s * 1.61)
        block(door, 0, 3.62, 0, 3.21, 7.24, 0.32, "a74334")
        b(door, 0, 4.85, 0.18, 2.31, 3.05, 0.15, "202c42")
        b(door, 0, 4.85, 0.27, 2.02, 2.76, 0.08, "573344")
        b(door, 0, 3.03, 0.23, 2.93, 0.38, 0.28, "e5b470")
        b(door, 0, 0.56, 0.17, 2.91, 0.82, 0.15, "3e4763")
        glow(I, stunt.DOOR + s * 2.76, 7.84, -4.75, 0.52, 0.37, 0.53, "ff3814")
    b(I, stunt.DOOR, 7.52, -5.21, 7.17, 0.49, 1, "182740")
    sign(T(stunt.DOOR, 7.94, -4.62) @ g.S(4.48, 1.12, 1), "ห้อง ๐๗")
    for j in range(6):
        z = 12 + j * 7.8
        for s in (-1, 1):
            m = T(8.65 * s, 0, z) @ Y(-s * pi / 2)
            b(m, 0, 4, 0, 7.8, 9, 0.53, "233662")
            for k in (-2.8, -0.94, 0.94, 2.8):
                b(m, k, 4.72, 0.32, 1.72, 6.4, 0.22, "315676")
                b(m, k, 3.67, 0.51, 1.76, 0.18, 0.19, "203050")
            b(m, -3.7, 5, 0.56, 0.69, 10, 1.32, "192540")
            glow(m, -3.7, 5, 1.29, 0.17, 8, 0.16, "52c6ff" if s == 1 else "ff924c")
            glow(m, 0, 9.72, 4.54, 1, 0.18, 7.4, "94e8ff")
    # Hurdle with yellow hazard tape.
    m = T(stunt.BENCH)
    for z in (-2.16, 2.16):
        b(m, 0, 0.75, z, 1.12, 1.5, 0.37, "152634")
        b(m, 0, 0.14, z, 1.8, 0.26, 0.63, "da6228")
    block(m, 0, 1.48, 0, 1.62, 0.38, 5.75, "b54a23")
    block(m, 0, 1.21, 0, 1.45, 0.32, 5.38, "282638")
    for z in (-2.13, -1.62, 1.62, 2.13):
        b(m, 0, 1.48, z, 1.65, 0.406, 0.225, "ffc252")
    # Small stack of textbooks supporting the key.
    for j, c in enumerate(("265579", "cc3e34", "266471", "794333")):
        m = T(stunt.KEY[0], 0.124 + j * 0.25, stunt.KEY[2]) @ Y(0.125 * sin(j * 6.93))
        block(m, 0, 0, 0, 1.54, 0.249, 1.28, c)
        b(m, 0.02, 0, 0.04, 1.53, 0.13, 1.25, "ffdeac")
    for j in range(19):
        x = -32 + j * 2.68
        b(
            T(x, 0.012, -2.87 + sin(j) * 1.48) @ Y(j),
            0,
            0,
            0,
            0.76,
            0.012,
            1.1,
            "8cafbf",
        )


def locker(m, x, seed):
    b = g.box
    c = ["146889", "197295", "23769b", "245479"][seed % 4]
    b(m, x, 3.63, -5.48, 2, 7.26, 1.12, "11263c")
    b(m, x, 3.66, -4.89, 1.92, 6.94, 0.18, c)
    for y in (6.09, 6.32, 6.55):
        b(m, x, y, -4.77, 1.06, 0.103, 0.13, "122c45")
    b(m, x + 0.57, 3.51, -4.74, 0.17, 0.82, 0.22, "bdced5")
    if seed % 3 == 0:
        b(m, x - 0.19, 4.7, -4.768, 0.91, 1.21, 0.077, "f2bb63", 0.17)
        b(m, x - 0.29, 5.27, -4.7, 0.32, 0.20, 0.05, "d24b35")


def prize(t, p):
    if t < stunt.PICKUP:
        return T(*stunt.KEY)
    m = p.hand(1)
    # The bow stays upright during the pickup, then follows the glove.
    lift = ramp(t, 5.2, 5.95)
    run = ramp(t, 8.35, 8.78)
    angle = -0.43 * lift + 0.55 * ramp(t, 6.55, 6.88)
    a = p.arms[1]
    return (
        T(*m[:3, 3])
        @ Y(-0.27 * lift + run * -0.74)
        @ Z(angle + 0.64 * run)
        @ X(run * (a.swing + a.flex - 1))
    )


def draw(t):
    h = stunt.hero(t)
    z = stunt.infected(t)
    cam = stunt.camera(t, h)
    g.f.use()
    g.f.clear(0.041, 0.086, 0.17)
    prog = g.p
    cam.apply(g)
    prog["actionLight"].value = 1
    prog["clock"].value = t
    prog["alarm"].value = 0.55 + 0.45 * cos(t * 9.5)
    prog["exposure"].value = 1 + 0.21 * pulse(t, 7.43, 7.5, 7.54, 7.75)
    prog["eyePoint"].value = tuple(
        np.asarray(cam.target)
        + cam.distance * (Y(cam.azimuth) @ X(-cam.elevation))[:3, 2]
    )
    prog["heroPos"].value = (h.x, h.z)
    prog["deadPos"].value = (z.x, z.z)
    prog["steps"].value = [tuple(p.ankle(s)[:3, 3]) for p in [h, z] for s in (-1, 1)]
    item = prize(t, h)
    prog["prize"].value = tuple(item[:3, 3])
    try:
        school(t, h)
        player(h, t)
        if t >= 7.06:
            player(z, t, True)
        prog["surface"].value = 1
        key(item)
        sparks(t)
    finally:
        prog["surface"].value = 0
        prog["actionLight"].value = 0
    return np.frombuffer(g.f.read(components=3), np.uint8).reshape(g.H, g.W, 3)[::-1]


def sparks(t):
    # Particles launched by each impact. World space keeps the camera moves honest.
    for start, x, y, z, count in [
        (2.06, -13.3, 0.14, -0.45, 11),
        (3.29, -6.59, 0.11, 0.5, 21),
        (4.10, -0.65, 0.14, -0.5, 11),
        (5.23, *stunt.KEY, 18),
        (7.45, stunt.DOOR, 3.3, -5, 27),
        (8.54, -0.48, 0.16, 0.58, 14),
    ]:
        u = t - start
        if not 0 < u < 0.62:
            continue
        for i in range(count):
            a = i * 2.4
            speed = 3 + 2 * sin(i * 7.6)
            life = 0.42 + 0.19 * cos(i * 2.07)
            if u > life:
                continue
            dx = cos(a) * speed * u
            dy = sin(pi * u / life) * speed * 0.18
            dz = sin(a) * speed * u
            col = "8acbef"
            if y > 1:
                dy += u * (i % 9 - 1)
                col = "ffc239"
            size = (1 - u / life) * 0.11
            glow(
                T(x + dx, y + dy, z + dz) @ Z(a + 4 * u),
                0,
                0,
                0,
                size * 0.59,
                size * 1.66,
                size * 0.51,
                col,
            )
    if 7.43 < t < 8.82:
        u = t - 7.43
        for j in range(9):
            m = (
                T(
                    stunt.DOOR + sin(j * 8) * (1 + u * 4),
                    max(0.08, 1 + u * (6 + j % 4) - 7 * u * u),
                    -5 + u * (3 + j % 4),
                )
                @ Z(u * (j + 2))
                @ X(7 * u + j)
            )
            g.box(m, 0, 0, 0, 0.43, 0.03, 0.53, "cedeef")
