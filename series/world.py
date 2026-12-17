"""Reusable sets and optional static props in the same world units as the cast."""

from functools import lru_cache
from math import sin, pi
from pathlib import Path
import numpy as np
import trimesh
from . import graphics as g


@lru_cache(None)
def model(path):
    path = Path(path)
    if path.suffix.lower() not in (".glb", ".obj"):
        raise ValueError("Expected GLB or OBJ")
    obj = trimesh.load_scene(path).to_mesh()
    if obj.is_empty or not np.isfinite(obj.vertices).all() or obj.extents.max() <= 0:
        raise ValueError("Invalid geometry")
    v = obj.vertices - obj.bounds.mean(axis=0)
    v[:, 1] -= v[:, 1].min()
    return g.mesh(v / obj.extents.max(), obj.faces)


def flashlight(m):
    g.box(m, 0, 0, 0, 0.35, 0.36, 1.3, "253348")
    g.box(m, 0, 0, 0.58, 0.58, 0.55, 0.35, "d68433")
    g.orb(m, 0, 0, 0.8, 0.5, 0.5, 0.18, "fff6ad")


def crate(x, z):
    a = g.T(x, 1, z)
    g.box(a, 0, 0, 0, 2, 2, 2, "975734")
    for s in [-1, 1]:
        g.box(a, s * 0.86, 0, 1, 0.23, 2, 0.16, "e4ae72")
        g.box(a, 0, 0, 1, 2.48, 0.22, 0.14, "cd925a", s * pi / 4)


def stage(scene, door, props):
    if scene == "school":
        g.hall()
    elif scene == "street":
        g.road()
    elif scene == "warehouse":
        g.hall()
        for s in [-1, 1]:
            for j in range(3):
                crate(s * (3 + j * 2.1), -1)
    else:
        g.home(door, scene == "bedroom")
    for prop in props:
        m = (
            g.T(*prop["xyz"])
            @ g.R(1, prop.get("yaw", 0))
            @ g.S(*([prop.get("size", 1)] * 3))
        )
        if prop["model"] == "flashlight":
            flashlight(m)
        else:
            g.draw(model(prop["model"]), m, prop.get("color", "b7c3d1"))
