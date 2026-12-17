"""Split R6 limb triangles on local Y=0, preserving UV seams and winding."""

from math import sin, cos, tan, radians
import numpy as np


def split(part, side, plane=0.0):
    src = np.column_stack((part["verts"], part["uvs"]))
    rows = []
    faces = []
    for tri in src[np.asarray(part["faces"])]:
        poly = []
        for i, b in enumerate(tri):
            a = tri[i - 1]
            if (a[1] - plane) * (b[1] - plane) < 0:
                v = a + (b - a) * ((a[1] - plane) / (a[1] - b[1]))
                v[1] = plane
                poly.append(v)
            if (b[1] - plane) * side >= 0:
                poly.append(b)
        if len(poly) < 3:
            continue
        start = len(rows)
        rows.extend(poly)
        for i in range(1, len(poly) - 1):
            faces.append((start, start + i, start + i + 1))
    if not faces:
        raise ValueError("Expected limb spanning local Y=0")
    rows = np.asarray(rows)
    return rows[:, :3], faces, rows[:, 3:]


def angles(part, mode, phase, speed, breath, override=None):
    arm = part.endswith("Arm")
    side = 1 if part.startswith("Right") else -1
    bend = 0
    if mode == "run":
        # Knee flexion peaks as the leg recovers behind the hip.
        bend = (
            (1.14 + 0.23 * side * sin(phase))
            if arm
            else -(0.10 + 1.28 * max(0, -side * cos(phase)) ** 1.6)
        )
        bend *= min(1, max(0, speed))
    elif mode == "dead":
        bend = (
            0.28 + 0.14 * side * sin(phase)
            if arm
            else -0.19 - 0.31 * max(0, side * cos(phase))
        )
    elif arm:
        if mode == "cell" and side == 1:
            bend = 1.82
        elif mode == "torch" and side == -1:
            bend = 1.12
        elif mode == "wave" and side == 1:
            bend = 0.68 + 0.26 * sin(phase)
        elif mode == "shield":
            bend = 1.32
        elif mode == "beckon":
            bend = 0.95 + 0.54 * sin(phase)
        elif mode == "reach":
            bend = 0.23
        elif mode not in ("sleep", "up", "point"):
            bend = 0.13 + 0.31 * breath
    elif mode != "sleep":
        bend = -0.28 * breath
    if override is not None:
        if not 0 <= override <= 105:
            raise ValueError("Flexion must be 0..105 degrees")
        bend = radians(override) * (1 if arm else -1)
    return bend


def seam(angle):
    # Intersection of both slab surfaces on the angle bisector.
    return tan(angle / 2)


def segments(part):
    from .kinematics import DISTAL

    v, f, uv = split(part, -1)
    lower = dict(verts=v, faces=f, uvs=uv)
    return split(part, 1), split(lower, 1, -DISTAL), split(lower, -1, -DISTAL)
