"""Articulated block rig in local studs. +Y up, -Z forward, right side +X.

Each integer beat is a foot strike. Stance is measured in world space,
so the runner can change speed without changing the contact point.
"""

from dataclasses import dataclass, field
from math import pi, sin, cos, atan2, acos, hypot, sqrt, floor
import numpy as np
from .motion import smooth


def T(x=0, y=0, z=0):
    a = np.eye(4)
    a[:3, 3] = x, y, z
    return a


def rot(i, a):
    j, k = (i + 1) % 3, (i + 2) % 3
    m = np.eye(4)
    m[j, j] = m[k, k] = cos(a)
    m[j, k], m[k, j] = -sin(a), sin(a)
    return m


def X(a):
    return rot(0, a)


def Y(a):
    return rot(1, a)


def Z(a):
    return rot(2, a)


def mix(a, b, w):
    return a + (b - a) * w


def ramp(t, a, b):
    return smooth((t - a) / (b - a))


def pulse(t, a, b, c, d):
    return ramp(t, a, b) * (1 - ramp(t, c, d))


def keys(t, *points):
    """Cubic Hermite, tangent zero at reversals and bounded on each interval."""

    def tangent(i):
        if i == 0 or i == len(points) - 1:
            return 0
        a, b, c = points[i - 1 : i + 2]
        l = (b[1] - a[1]) / (b[0] - a[0])
        r = (c[1] - b[1]) / (c[0] - b[0])
        return 0 if l * r <= 0 else 2 * l * r / (l + r)

    if t <= points[0][0]:
        return points[0][1]
    for i, ((a, p), (b, q)) in enumerate(zip(points, points[1:])):
        if t < b:
            u = (t - a) / (b - a)
            return mix(p, q, smooth(u)) + (b - a) * u * (1 - u) * (
                (1 - u) * tangent(i) - u * tangent(i + 1)
            )
    return points[-1][1]


# Joint angles in radians. Flexion has opposite signs on arms and legs.
@dataclass
class Chain:
    swing: float = 0
    flex: float = 0
    tip: float = 0
    spread: float = 0
    swivel: float = 0

    def blend(self, other, w):
        return Chain(
            *(mix(a, b, w) for a, b in zip(vars(self).values(), vars(other).values()))
        )

    def matrices(self, base, length, lower):
        upper = base @ Y(self.swivel) @ Z(self.spread) @ X(self.swing)
        fore = upper @ T(0, -length) @ X(self.flex)
        end = fore @ T(0, -lower) @ X(self.tip)
        return upper, fore, end


THIGH, SHIN, SOLE = 0.92, 0.79, 0.30
ARM, FORE, PALM = 0.87, 0.70, 0.21


def aim(forward, down, a, b, sign, pitch=0):
    c = (forward * forward + down * down - a * a - b * b) / (2 * a * b)
    angle = sign * acos(max(-1, min(1, c)))
    base = atan2(forward, down) - atan2(b * sin(angle), a + b * cos(angle))
    return Chain(base, angle, pitch - base - angle)


@dataclass
class Pose:
    x: float = 0
    z: float = 0
    height: float = 1.91
    scale: float = 1.0
    yaw: float = 0
    lean: float = 0
    twist: float = 0
    roll: float = 0
    look: float = 0
    nod: float = 0
    tilt: float = 0
    face: str = "worried"
    blink: float = 0
    eyes: int = 0
    arms: dict = field(default_factory=dict)
    legs: dict = field(default_factory=dict)

    def hips(self):
        return (
            T(self.x, self.height * self.scale, self.z)
            @ Y(pi + self.yaw)
            @ np.diag([self.scale] * 3 + [1])
        )

    def chest(self):
        return self.hips() @ Y(self.twist) @ Z(self.roll) @ X(-self.lean)

    def shoulder(self, s):
        return self.chest() @ T(1.44 * s, 1.68)

    def hand(self, s):
        return self.arms[s].matrices(self.shoulder(s), ARM, FORE)[-1] @ T(0, -PALM)

    def reach(self, s, point):
        """Solve to the palm centre, choosing elbow forward from the rest pose."""
        x, y, z, _ = np.linalg.solve(self.shoulder(s), [*point, 1])
        arm = aim(hypot(x, z), -y, ARM, FORE + PALM, 1)
        arm.swivel = atan2(-x, -z)
        arm.tip = 0
        return arm

    def ankle(self, s):
        return self.legs[s].matrices(self.hips() @ T(0.5 * s), THIGH, SHIN)[-1]

    def plant(self, feet):
        # Forward offset, sole height, toe pitch. Use a shared hip for both legs.
        for f, lift, _ in feet.values():
            self.height = min(
                self.height,
                SOLE + lift + sqrt(max(0, (THIGH + SHIN) ** 2 - f * f)) - 0.008,
            )
        for s, (f, lift, a) in feet.items():
            self.legs[s] = aim(f, self.height - SOLE - lift, THIGH, SHIN, -1, a)


def sprint(beat, distance, mark, weight=1, clearance=0.78):
    """mark(n) returns the planted foot position for step n along the path."""
    p = Pose()
    phase = pi * (beat - 0.075)
    p.height = mix(1.91, 1.88 - 0.10 * cos(2 * pi * beat), weight)
    p.lean = 0.32 * weight
    p.twist = -0.21 * cos(phase) * weight
    p.roll = 0.078 * sin(phase) * weight
    p.nod = 0.21 * weight
    p.look = -p.twist * 0.78
    feet = {}
    for s in (-1, 1):
        parity = 0 if s == 1 else 1
        n = 2 * floor((beat + 0.185 - parity) / 2) + parity
        u = max(0, min(1, (beat - n - 0.185) / 1.63))
        lift = sin(pi * u) ** 1.72
        f = mix(mark(n), mark(n + 2), smooth(u)) - distance
        pitch = (-0.93 + 0.99 * ramp(u, 0.32, 0.86)) * lift
        feet[s] = (f, clearance * lift * weight, pitch * weight)
        swing = s * cos(phase)
        p.arms[s] = Chain(
            mix(-0.13, -0.28 - 0.98 * swing, weight),
            mix(0.32, 1.18 - 0.31 * swing, weight),
            -0.17 * weight,
            s * (0.10 + 0.10 * weight),
        )
    p.plant(feet)
    return p


def sprint_beats(seconds, height):
    """Contact count at 0.30 seconds per step, up to 12 studs of travel."""
    return min(5 / height, seconds / 0.30)
