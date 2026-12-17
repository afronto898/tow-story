"""World layout in studs. Neighbouring locations can be visited by route()."""

from math import pi

from collections import deque

LINKS = {
    "street": ["home", "school", "warehouse", "market"],
    "home": ["bedroom", "kitchen", "bathroom"],
}


def route(a, b):
    q = deque([[a]])
    seen = {a}
    while q:
        path = q.popleft()
        x = path[-1]
        if x == b:
            return path
        for n in LINKS.get(x, []) + [k for k, v in LINKS.items() if x in v]:
            if n not in seen:
                seen.add(n)
                q.append(path + [n])
    raise ValueError((a, b))


def stock(side, row, slot):
    return ("ef573a", "ffd34c", "36bea7", "884aaf", "f79520", "3987d0")[
        (row * 7 + slot + side) % 6
    ]


def shelves(g):
    B = g.box
    for side in [-1, 1]:
        x = side * 6.38
        B(g.I, x, 3, -0.5, 0.3, 6.2, 11, "254053")
        for row in range(5):
            h = 0.34 + 1.21 * row
            B(g.I, x - side * 0.76, h, -0.5, 1.62, 0.15, 11, "dee6dd")
            B(g.I, x - side * 1.57, h, -0.5, 0.11, 0.19, 11, "ff9955")
            for slot in range(13):
                z = slot * 0.81 - 5.45
                color = stock(side, row, slot // 2)
                B(g.I, x - side * 1.04, h + 0.53, z, 0.62, 0.91, 0.73, color)
                B(g.I, x - side * 1.36, h + 0.61, z, 0.04, 0.27, 0.51, "fff4b7")
        B(g.I, x - side * 0.81, 6.06, -0.5, 1.72, 0.26, 11, "11cbb5")


def market(g, opening=0):
    B = g.box
    I = g.I
    B(I, 0, -0.11, 0, 38, 0.2, 27, "71939b")
    for j in range(-9, 10):
        B(I, j * 2, 0, 0, 0.025, 0.015, 25, "324456")
    for j in range(-6, 7):
        B(I, 0, 0, j * 2, 38, 0.015, 0.025, "324456")
    B(I, 0, 8.6, 0, 38, 0.24, 25, "234051")
    for j in [-5, -1, 3, 7]:
        B(I, 0, 8.38, j, 6, 0.16, 0.46, "fffbd6")
    for s in (-1, 1):
        B(I, s * 11.1, 4, -7, 15.8, 8, 0.34, "197871")
        B(I, s * 3.36, 3.7, -6.94, 0.33, 7.4, 0.47, "0c283a")
        x = s * (1.62 + 3.1 * opening)
        for y in [0.23, 3.1, 6.94]:
            B(I, x, y, -6.92, 3.24, 0.2, 0.18, "e8e9d8")
        B(I, x - s * 1.53, 3.6, -6.92, 0.13, 6.88, 0.17, "b0cad2")
        B(I, x - s * 1.2, 3.22, -6.68, 0.12, 1.42, 0.22, "ffcd49")
    B(I, 0, 7.62, -7, 14, 0.96, 0.53, "df4338")
    B(I, 0, 7.91, -6.7, 14, 0.17, 0.12, "ffc14a")
    B(I, 0, 4, -24, 80, 30, 1, "193145")
    B(I, 0, -0.2, -16, 28, 0.32, 19, "274354")
    for i in range(-3, 4):
        B(I, i * 3, 4, -20, 2.96, 10, 2, "14283d")
        for k in range(3):
            B(
                I,
                i * 3,
                2 + 2.45 * k,
                -18.95,
                1.74,
                1.36,
                0.15,
                "ffb253" if (i + k) % 3 == 0 else "30516e",
            )
    B(I, -1.8, 2.97, -13, 0.16, 6, 0.16, "182931")
    B(I, -1.8, 6, -13, 1.02, 0.45, 0.52, "ffbf57")
    shelves(g)


def counter(g, pulse):
    B = g.box
    I = g.I
    B(I, 0, 1.35, 0, 6, 2.7, 1.7, "147468")
    B(I, 0, 2.8, 0, 6.3, 0.22, 2, "eff5d9")
    B(I, 0, 3.62, 0, 2.7, 1.4, 1, "243142")
    B(I, 0, 3.65, 0.53, 2.5, 1.2, 0.1, "495460")
    for k in range(7):
        B(I, -1 + k * 0.19, 3.64, 0.61, 0.1, 0.95, 0.1, "131725")
    B(I, 0.67, 3.92, 0.63, 0.83, 0.32, 0.08, "fcad32" if pulse else "443739")
    for x in [0.4, 0.93]:
        g.orb(I, x, 3.4, 0.72, 0.35, 0.35, 0.28, "16192a")
    B(I, -1, 5.1, 0, 0.052, 2.1, 0.07, "abbddd", 0.32)


def tin(g, x, z, angle):
    m = g.T(x, 0.345, z) @ g.R(1, pi / 2) @ g.R(0, angle)
    for sign in [-1, 1]:
        g.box(m, sign * 0.49, 0, 0, 0.09, 0.58, 0.58, "bcc9cb")
    for k in range(6):
        g.box(m @ g.R(0, k * 0.5236), 0, 0, 0, 0.95, 0.68, 0.18, "f14328")
        g.box(m @ g.R(0, k * 0.5236), 0.16, 0, 0, 0.24, 0.71, 0.18, "ffe6a9")


def room(g, name):
    g.home()
    for s in [-1, 1]:
        g.box(g.I, 4 * s, 1.35, -2, 3.6, 2.7, 3, "277986")
        g.box(g.I, 4 * s, 2.79, -2, 3.82, 0.22, 3.2, "f5eeda")
        if name == "kitchen":
            for x in [3.35, 4.55]:
                g.orb(g.I, x * s, 2.95, -1.65, 1, 0.11, 1, "273444")
            g.box(g.I, 4 * s, 6, -3, 3.6, 2.6, 1.23, "c17741")
        else:
            g.orb(g.I, 4 * s, 3, -1.9, 2.37, 0.46, 1.8, "cef6ff")
            g.box(g.I, 4 * s, 5.6, -3.74, 3.25, 3, 0.24, "97cbd8")
            g.box(g.I, 4 * s, 3.48, -2.96, 0.17, 1, 0.19, "b6bac2")
