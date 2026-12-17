"""Flat-floor R6 motion. Distances in local studs unless explicitly world space."""

from dataclasses import dataclass
from math import atan2, acos, cos, sin, hypot, sqrt, ceil, floor, pi, radians
from .motion import smooth

DISTAL = 0.62
SHOULDER = 0.86
PALM = 0.84


@dataclass(frozen=True)
class Chain:
    base: float
    hinge: float
    tip: float
    error: float


def solve(forward, down, upper, lower, sign):
    """Two-link IK measured from down towards forward, with joint limits."""
    d = hypot(forward, down)
    minimum = sqrt(upper**2 + lower**2 + 2 * upper * lower * cos(radians(105)))
    reach = max(minimum, min(d, upper + lower))
    c = (reach**2 - upper**2 - lower**2) / (2 * upper * lower)
    bend = sign * acos(max(-1, min(1, c)))
    base = atan2(forward, down) - atan2(lower * sin(bend), upper + lower * cos(bend))
    return Chain(base, bend, -base - bend, abs(reach - d))


def arm(delta):
    x, y, z = delta
    return atan2(-x, -z) if hypot(x, z) > 1e-8 else 0, solve(
        hypot(x, z), -y, SHOULDER, PALM, 1
    )


@dataclass(frozen=True)
class Plant:
    offset: float
    lift: float
    grounded: bool


def travel(u):
    """Cubic ease with matched constant-speed centre and zero endpoint speed."""
    u = max(0, min(1, u))
    if u > 0.5:
        return 1 - travel(1 - u)
    ramp = 0.15
    return (u * u / (2 * ramp) if u < ramp else u - ramp / 2) / (1 - ramp)


def stride(distance, u):
    if distance <= 0:
        return {s: Plant(0, 0, True) for s in (-1, 1)}, 0, 0
    count = max(2, ceil(distance / 0.70) + 1)
    span = distance / (count - 1)
    phase = travel(u) * count
    i = min(count - 1, int(phase))
    v = phase - i
    feet = {}
    for s in (-1, 1):
        moving = s == (1 if i % 2 else -1)
        z = i * span
        lift = 0
        if moving:
            a = max(0, (i - 1) * span)
            b = min(distance, (i + 1) * span)
            z = a + (b - a) * smooth(v)
            lift = min(0.37, (b - a) * 0.28) * sin(pi * v) ** 2
        feet[s] = Plant(z - distance * travel(u), lift, not moving or lift < 1e-9)
    weight = smooth(u / 0.17) * smooth((1 - u) / 0.17)
    return feet, phase * pi, weight


def legs(distance, u, crouch=0):
    feet, phase, weight = stride(distance, u)
    # Lower both hips together to keep the longest planted chain reachable.
    pelvis = min(
        sqrt((1 + DISTAL) ** 2 - f.offset**2) + 1 - DISTAL + f.lift
        for f in feet.values()
    )
    pelvis -= 0.025 + min(0.24, crouch * 0.18) + 0.06 * weight * cos(phase) ** 2
    poses = {
        s: solve(f.offset, pelvis - (1 - DISTAL) - f.lift, 1, DISTAL, -1)
        for s, f in feet.items()
    }
    return pelvis, poses, phase, weight


def stabilized_camera(u):
    return 0.6 * smooth(u) + 0.4 * travel(u)


def handle(scene, opening):
    if scene == "market":
        return 0.42 + 3.1 * opening, 3.22, -6.68
    a = 1.43 * opening
    return (
        -2.45 + 4.43 * cos(a) - 0.49 * sin(a),
        3.51,
        -4.69 + 4.43 * sin(a) + 0.49 * cos(a),
    )


def door_pose(scene, opening, height):
    x, y, z = handle(scene, opening)
    # Reach with the near arm while following the handle from inside.
    side = 1 if scene == "market" else -1
    vertical = y / height - (1 + legs(0, 0)[0] + SHOULDER)
    gap = min(1.31, sqrt(max(0, 1.68**2 - vertical**2)))
    return x - 1.5 * side * height, z + gap * height, side, (x, y, z)


def blink_amount(time, offset=0):
    # Short closing stroke and a slower opening.
    phase = (time + offset) % 3.07
    return smooth(phase / 0.065) * smooth((0.175 - phase) / 0.11)


def transition(u):
    return smooth(u / 0.14) * smooth((1 - u) / 0.14)
