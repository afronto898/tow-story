"""Choreography for the school chase. Times in seconds, floor in studs."""

from math import pi, sin, cos
from .performance import Pose, Chain, pulse, ramp, mix, sprint, THIGH, SHIN, SOLE, aim

SIDES = (-1, 1)
PICKUP = 5.2
KEY = (2.22, 1.84, 1.44)
DOOR = -3.5
BENCH = -9.9
DURATION = 12.0


def mark(n):
    if n <= 7:
        return -13.2 + (n - 7) * 2.4
    if n <= 9:
        return -6.6 + (n - 8) * 2.4
    return -2.12 if n == 10 else 0.62 if n % 2 == 0 else -0.66


def approach(t):
    r = t / 0.3
    if t < 2.1:
        x = mark(r)
    elif t < 3.3:
        u = (t - 2.1) / 1.2
        r = 7 + u
        x = -13.2 + 9.6 * u - 3 * (3 * u * u - 2 * u * u * u)
    else:
        r = 8 + (t - 3.3) / 0.3
        u = max(0, r - 9)
        x = (
            -6.6 + 2.4 * (r - 8)
            if r < 9
            else -4.2 + 2.4 * u - 0.2 * u * u - (1.2 / 27) * u**3
        )
    w = 1 - ramp(t, 3.84, 4.5)

    def foot(n):
        if r < 7:
            return -13.2 + (n - 7) * 2.4
        if r < 8:
            return x + (n - r) * 2.4
        return -6.6 + (n - 8) * 2.4 if n < 8 else mark(n)

    p = sprint(r, x, foot, w)
    p.x = x
    p.yaw = pi / 2
    check = pulse(t, 0.47, 0.85, 1.13, 1.55)
    p.look -= 0.96 * check + 0.22
    p.twist -= 0.37 * check
    p.tilt = 0.13 * check
    p.face = "shock" if 0.66 < t < 1.28 else "worried"
    p.blink = pulse(t, 0.5, 0.55, 0.57, 0.65) + pulse(t, 1.34, 1.39, 1.41, 1.48)
    load = pulse(t, 1.79, 1.97, 1.97, 2.1)
    impact = pulse(t, 3.3, 3.4, 3.4, 3.63)
    stop = pulse(t, 3.81, 4.16, 4.16, 4.43)
    if load + impact + stop > 0:
        drop = 0.33 * load + 0.34 * impact + 0.19 * stop
        p.height -= drop
        p.lean += 0.21 * load + 0.21 * impact - 0.51 * stop
        for s in SIDES:
            m = p.ankle(s)
            l = p.legs[s]
            f = THIGH * sin(l.swing) + SHIN * sin(l.swing + l.flex)
            p.legs[s] = aim(
                f,
                p.height - max(SOLE, m[1, 3] + drop),
                THIGH,
                SHIN,
                -1,
                l.swing + l.flex + l.tip,
            )
            p.arms[s] = p.arms[s].blend(Chain(-0.64, 0.66, 0, s * 0.32), load * 0.63)
            p.arms[s] = p.arms[s].blend(Chain(-0.34, 0.79, 0, s * 0.59), impact * 0.72)
            p.arms[s] = p.arms[s].blend(Chain(0.66, 0.54, 0, s * 0.38), stop)
    if 2.1 <= t < 3.3:
        u = (t - 2.1) / 1.2
        arc = 4 * u * (1 - u)
        p.height += 2.36 * arc
        p.lean += 0.18 * arc
        p.roll -= 0.19 * arc
        p.look -= 0.44 * arc
        p.twist -= 0.37 * arc
        p.nod -= 0.16 * arc
        p.face = "angry"
        fold = pulse(u, 0, 0.29, 0.61, 1)
        for s in SIDES:
            leg = (
                Chain(1.95 - 0.51 * u, -1.88 + 0.89 * u, -0.16)
                if s == 1
                else Chain(0.15 + 0.63 * u, -2.14 + 0.47 * u, 0.52)
            )
            arm = (
                Chain(-1.61 + 0.7 * u, 0.49, -0.16, 0.42)
                if s == 1
                else Chain(1.33 - 0.6 * u, 0.98, -0.21, -0.42)
            )
            p.legs[s] = p.legs[s].blend(leg, fold)
            p.arms[s] = p.arms[s].blend(arm, fold)
    return p


def pickup(t):
    p = Pose()
    settle = ramp(t, 4.5, 4.77)
    bend = pulse(t, 4.55, 5.13, 5.24, 5.99)
    startle = pulse(t, 6.49, 6.81, 6.81, 7.23)
    turn = ramp(t, 6.60, 7.13)
    recoil = pulse(t, 7.87, 8.12, 8.12, 8.4)
    second = ramp(t, 7.96, 8.4)
    p.yaw = pi / 2 - 1.00 * turn - (pi / 2 - 1) * second
    # Pivot about the planted shoe, switching support during the reaction cut.
    pivot = 0.5 * turn
    p.x = -0.66 * (1 - cos(pivot * 2)) - 0.5 * sin(pivot * 2)
    p.z = -0.5 * (1 - cos(pivot * 2)) + 0.66 * sin(pivot * 2)
    reset = ramp(t, 7.16, 7.94)
    p.x = mix(p.x, 0.5 * (cos(pi / 2 - 1) - 1) - 0.62 * sin(pi / 2 - 1), reset)
    p.z = mix(p.z, 0.62 * (1 - cos(pi / 2 - 1)) - 0.5 * sin(pi / 2 - 1), reset)
    if second > 0:
        p.x = 0.5 * (cos(p.yaw) - 1) - 0.62 * sin(p.yaw)
        p.z = 0.62 * (1 - cos(p.yaw)) - 0.5 * sin(p.yaw)
    p.height = (
        1.88 - 0.46 * bend - 0.26 * startle - 0.27 * recoil + 0.04 * sin((t - 4.5) * 10)
    )
    p.lean = (
        0.62 * bend
        + 0.08 * settle
        - 0.19 * startle
        - 0.3 * recoil
        + 0.32 * ramp(t, 8.13, 8.4)
    )
    p.twist = -0.45 * ramp(t, 5.31, 6.12) - 0.49 * turn + 0.94 * ramp(t, 7.96, 8.4)
    p.roll = -0.14 * startle + 0.12 * recoil
    p.look = -0.22 - 0.96 * ramp(t, 6.46, 6.84) + 0.94 * ramp(t, 7.95, 8.39)
    p.nod = -0.37 * settle + 0.57 * bend + 0.41 * ramp(t, 5.47, 6.08) + 0.12 * startle
    p.tilt = -0.19 * pulse(t, 5.76, 6.22, 6.43, 6.82)
    p.blink = pulse(t, 5.49, 5.54, 5.55, 5.62) + pulse(t, 6.47, 6.51, 6.53, 6.6)
    p.face = "shock" if t > 6.53 else "happy" if t > 5.82 else "sus"
    p.eyes = -1 if t > 6.42 else 1 if t < 5.68 else 0
    p.plant(
        {
            1: (0.62, 0.29 * pulse(t, 6.6, 6.84, 6.84, 7.12), 0),
            -1: (-0.66, 0.32 * pulse(t, 7.95, 8.16, 8.16, 8.4), 0),
        }
    )
    p.arms[-1] = Chain(
        -0.13 - 0.88 * bend + 0.8 * turn,
        0.32 + 0.56 * turn,
        -0.15 * turn,
        -0.1 - 0.22 * bend - 0.46 * turn,
    )
    grip = Chain(0.22, 1.58, -0.13, 0.1)
    if t <= PICKUP:
        p.arms[1] = Chain(-0.13, 0.32, 0, 0.1).blend(
            p.reach(1, KEY), ramp(t, 4.6, 5.13)
        )
    else:
        p.arms[1] = pickup(PICKUP).arms[1].blend(grip, ramp(t, PICKUP, 6.01))
        p.arms[1] = p.arms[1].blend(Chain(-0.59, 1.83, -0.27, 0.32), ramp(t, 6.5, 6.88))
    if t < 4.71:
        end = approach(4.5)
        w = ramp(t, 4.5, 4.71)
        p.height = mix(end.height, p.height, w)
        p.plant({1: (0.62, 0, 0), -1: (-0.66, 0, 0)})
    return p


def escape(t):
    u = t - 8.4
    r = u / 0.30

    def launch(n):
        return -0.66 if n < 0 else 0.62 if n == 0 else 2.4 * n - 0.6

    z = 2.4 * r - 0.6 if r >= 0.5 else 2.4 * r * r
    p = sprint(r, z, launch)
    p.z = z
    check = pulse(u, 0.59, 1.03, 1.38, 1.91)
    p.twist -= 0.46 * check
    p.look -= 1.18 * check
    p.nod += 0.14 * check
    p.lean += 0.23 * pulse(u, 0, 0.23, 0.23, 0.6)
    p.face = "terror" if u < 1.68 else "shock" if t >= 11.71 else "angry"
    p.nod += 0.19 * ramp(t, 11.5, 11.92)
    p.blink = pulse(t, 11.62, 11.65, 11.67, 11.73)
    p.eyes = 1 if 11.39 < t < 11.65 else 0
    p.blink += pulse(u, 1.51, 1.56, 1.57, 1.65)
    if u < 0.32:
        start = pickup(8.4)
        w = ramp(u, 0, 0.32)
        feet = {}
        for s in SIDES:
            ankle = p.ankle(s)
            a = p.legs[s]
            feet[s] = (ankle[2, 3] - p.z, ankle[1, 3] - SOLE, a.swing + a.flex + a.tip)
        if r < 0.815:
            v = r / 0.815
            feet[-1] = (
                mix(-0.66, 1.8, ramp(v, 0, 1)) - p.z,
                0.55 * sin(pi * v) ** 2,
                -0.43 * sin(pi * v) ** 2,
            )
        for field in ("lean", "look", "twist", "roll", "nod", "height"):
            setattr(p, field, mix(getattr(start, field), getattr(p, field), w))
        for s in SIDES:
            p.arms[s] = start.arms[s].blend(p.arms[s], w)
        p.plant(feet)
    return p


def hero(t):
    return approach(t) if t < 4.5 else pickup(t) if t < 8.4 else escape(t)


def infected(t):
    u = t - 7.15
    r = u / 0.315
    p = sprint(r, r * 2.1, lambda n: n * 2.1)
    p.x = DOOR + 2.13 * ramp(t, 7.67, 9.36)
    p.z = -10.3 + 2.1 * r
    p.yaw = 0.33 * pulse(t, 7.62, 8.04, 8.87, 9.47)
    p.lean += 0.15 + 0.19 * pulse(t, 8.6, 8.95, 8.99, 9.32)
    p.roll += 0.13 * sin(5 * u)
    p.tilt = -0.29 + 0.06 * sin(12 * u)
    p.face = "evil"
    for s in SIDES:
        p.arms[s] = Chain(
            1.61 + s * 0.25 * cos(8 * u),
            0.38 + 0.16 * sin(11 * u + s),
            -0.45,
            s * (0.12 + 0.17 * cos(9 * u)),
        )
    return p


CUTS = (0, 0.72, 2.08, 3.33, 4.63, 5.53, 7.06, 8.37, 10.04, 11.17, DURATION)


def camera(t, p):
    from .lens import Camera, follow, impact

    if t < 0.72:
        u = ramp(t, 0, 0.8)
        return follow(
            p,
            3.56 + 1.03 * u,
            1.64 + 1.24 * u,
            0.33 + 0.53 * u,
            0.43,
            -0.12,
            0.066 - 0.04 * u,
            42,
        )
    if t < 2.08:
        u = ramp(t, 0.8, 2.08)
        return follow(
            p,
            5.08 + 0.92 * u,
            2.89,
            0.88 - 0.53 * u,
            0.33,
            0.052 - 0.12 * u,
            0.025 * sin(4 * t),
        )
    if t < 3.33:
        u = ramp(t, 2.08, 3.33)
        return follow(
            p,
            6.94 - 0.87 * sin(pi * u),
            3.06 + 1.26 * sin(pi * u),
            0.13 + 0.46 * u,
            0.35,
            -0.115,
            -0.062 * sin(pi * u),
            41,
        )
    if t < 4.63:
        u = ramp(t, 3.33, 4.63)
        return follow(
            p,
            5.89 + 0.46 * u,
            2.28 + 0.38 * u + impact(t, 3.35, 0.46),
            0.54 - 0.40 * u,
            0.49 + 0.43 * u,
            0.08 + 0.07 * u,
            0.06 * impact(t, 3.35),
        )
    if t < 5.53:
        u = ramp(t, 4.63, 5.53)
        return Camera(
            (1.46 + 0.19 * u, 2.32 - 0.28 * u, 1.18),
            3.62 - 0.82 * u,
            0.29,
            0.12,
            -0.057,
        )
    if t < 7.06:
        u = ramp(t, 5.53, 6.37)
        v = ramp(t, 6.53, 7.06)
        return Camera(
            (0.53 - 1.65 * v, 3.28 + 0.47 * u - 0.32 * v, 0.62),
            4.48 - 1.28 * u + 1.1 * v,
            0.86 - 0.49 * u - 0.45 * v,
            0.072 - 0.12 * u,
            0.056 * v,
            33,
        )
    if t < 8.37:
        u = ramp(t, 7.13, 8.37)
        return Camera(
            (DOOR, 3.11 + impact(t, 7.67, 0.43), -4.6 + 2.28 * u),
            5.76 - 1.66 * u,
            -0.11 + 0.14 * u,
            -0.13,
            0.051 + 0.044 * impact(t, 7.67),
            39,
        )
    if t < 10.04:
        u = ramp(t, 8.37, 10.04)
        return Camera(
            (-1.12 + 0.18 * u, 2.86, p.z),
            7.54 - 1.71 * u,
            0.18 - 0.47 * u,
            -0.054,
            0.035 * cos(5 * t),
            39,
        )
    if t < 11.17:
        u = ramp(t, 10.04, 11.17)
        return follow(
            p, 5.62, 0.99 + 1.39 * u, -1.12 + 0.44 * u, 0.37, -0.048, -0.096, 43
        )
    u = ramp(t, 11.17, 12)
    return follow(
        p, 4.57 - 1.19 * u, 3.63 + 0.60 * u, -0.29 + 0.31 * u, 0.54, 0.035, 0.047, 36
    )
