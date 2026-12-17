"""Virtual camera. Frame by subject width at the focus plane, independent of lens."""

from dataclasses import dataclass
from math import tan, radians, cos, sin, exp
import numpy as np
from .performance import X, Y, Z, T


@dataclass(frozen=True)
class Camera:
    target: tuple
    width: float
    azimuth: float = 0
    elevation: float = 0
    roll: float = 0
    fov: float = 37

    @property
    def focal(self):
        return 1 / tan(radians(self.fov) / 2)

    @property
    def distance(self):
        return self.width * self.focal * 0.5

    def matrix(self, aspect=9 / 16):
        k = self.focal
        projection = np.array(
            [
                [k, 0, 0, 0],
                [0, k * aspect, 0, 0],
                [0, 0, -1.002, -0.2002],
                [0, 0, -1, 0],
            ]
        )
        return (
            projection
            @ T(0, 0, -self.distance)
            @ Z(self.roll)
            @ X(self.elevation)
            @ Y(-self.azimuth)
            @ T(*(-np.array(self.target)))
        )

    def project(self, point):
        v = self.matrix() @ [*point, 1]
        return v[:2] / v[3]

    def apply(self, g):
        g.p["cam"].write(self.matrix().T.astype("f4").tobytes())


def impact(t, start, power=1):
    u = t - start
    return power * exp(-12 * u) * sin(46 * u) if u >= 0 else 0


def follow(pose, width, height, angle, lead=0, elevation=0, roll=0, fov=37):
    """Travel with the pelvis horizontally, leaving room in front of the face."""
    return Camera(
        (pose.x + lead * sin(pose.yaw), height, pose.z + lead * cos(pose.yaw)),
        width,
        angle,
        elevation,
        roll,
        fov,
    )


PRESETS = ("low", "follow", "push")


def preset(name, x, z, scale, u):
    """Three repeatable coverage choices for a moving or stationary subject."""
    if name == "low":
        return Camera(
            (x, scale * (1.78 + 1.06 * u), z),
            5.4 * scale,
            -0.56 + 0.36 * u,
            -0.14,
            0.035,
            43,
        )
    if name == "follow":
        return Camera(
            (x, 2.91 * scale, z), 5.91 * scale, 0.43 - 0.63 * u, 0.06, 0.02, 37
        )
    if name == "push":
        return Camera(
            (x, (3.04 + 1.22 * u) * scale, z),
            (6.12 - 3.14 * u) * scale,
            0.13 * (1 - u),
            0.05,
            0,
            33,
        )
    raise ValueError(name)
