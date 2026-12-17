"""Fixed-step navigation and prop dynamics, independent of the renderer."""

from math import hypot, atan2, pi, sin, cos
from dataclasses import dataclass


@dataclass
class Walker:
    x: float
    z: float
    yaw: float = 0
    alert: float = 0


def step(crowd, dt, target, obstacles=(), noise=None):
    if not 0 < dt <= 0.1:
        raise ValueError("Use a fixed time step")
    for i, w in enumerate(crowd):
        w.alert = max(0, w.alert - dt)
        if noise and hypot(w.x - noise[0], w.z - noise[1]) < noise[2]:
            w.alert = 2.0
        tx, tz = noise[:2] if noise and w.alert else target
        dx, dz = tx - w.x, tz - w.z
        yaw = atan2(dx, dz)
        w.yaw += max(-dt * 4, min(dt * 4, (yaw - w.yaw + pi) % (2 * pi) - pi))
        speed = min(3.8 if w.alert else 2.65, max(0, hypot(dx, dz) - 2))
        for angle in (0, 0.63, -0.63, 1.35, -1.35):
            x = w.x + sin(yaw + angle) * speed * dt
            z = w.z + cos(yaw + angle) * speed * dt
            if any(
                abs(x - ox) < rx + 1.4 and abs(z - oz) < rz + 1.4
                for ox, oz, rx, rz in obstacles
            ):
                continue
            if any(
                j != i and hypot(x - other.x, z - other.z) < 3.62
                for j, other in enumerate(crowd)
            ):
                continue
            w.x, w.z = x, z
            break


def trajectory(frames, turn=False):
    if frames < 1:
        raise ValueError("Empty motion")
    group = [
        Walker(x, -9 - abs(x) * 0.58, 1.48 if turn else 0) for x in (-4.0, 0.0, 4.0)
    ]
    track = []
    for j in range(frames):
        t = j / 24
        noise = (0, 1, 25) if turn and t >= 0.25 else None
        step(
            group,
            1 / 24,
            (10, -9) if turn and not noise else (0, 2 + t * 3.4),
            noise=noise,
        )
        track.append([(w.x, w.z, w.yaw) for w in group])
    return track


def roll(u):
    # Friction slows the cylinder until it hits the shoe and bounces back.
    travel = 3.55 * (1 - (1 - min(1, u / 0.79)) ** 1.46)
    if u > 0.79:
        travel -= 0.18 * (1 - (1 - (u - 0.79) / 0.21) ** 2)
    return -4.5 + travel, travel / 0.345


def fragments(t):
    for j in range(8):
        v = 1.7 + j * 0.34
        yield (
            cos(j * 2.4) * v * t,
            max(0.08, 1.8 + v * t - 4.905 * t * t),
            sin(j * 2.4) * v * t,
        )
