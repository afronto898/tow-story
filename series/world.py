"""Reusable sets and optional static props in the same world units as the cast."""

from functools import lru_cache
from math import sin, pi
from pathlib import Path
import numpy as np
import trimesh
from . import decor
from . import graphics as g, locations


@lru_cache(None)
def model(path):
    path = Path(path)
    if path.suffix.lower() not in (".glb", ".obj"):
        raise ValueError("Expected GLB or OBJ")
    scene = trimesh.load_scene(path)
    obj = scene.to_mesh()
    if obj.is_empty or not np.isfinite(obj.vertices).all() or obj.extents.max() <= 0:
        raise ValueError("Invalid geometry")
    v = obj.vertices - obj.bounds.mean(axis=0)
    v[:, 1] -= v[:, 1].min()
    parts = []
    for part in scene.dump():
        if not isinstance(part, trimesh.Trimesh):
            continue
        vis = part.visual
        uv = getattr(vis, "uv", None)
        mat = getattr(vis, "material", None)
        image = getattr(mat, "baseColorTexture", None) or getattr(mat, "image", None)
        texture = None
        if uv is not None and image is not None:
            img = image.convert("RGBA").transpose(1)
            texture = g.g.texture(img.size, 4, img.tobytes())
            texture.build_mipmaps()
        color = getattr(mat, "main_color", None)
        color = None if color is None else tuple(np.asarray(color[:3]) / 255.0)
        points = (part.vertices - obj.bounds.mean(axis=0)) / obj.extents.max()
        points[:, 1] += obj.extents[1] / obj.extents.max() / 2
        parts.append((g.mesh(points, part.faces, uv), color, texture))
    if not parts:
        raise ValueError(path)
    return parts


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
    if scene == "market":
        locations.market(g, door / 1.43)
    elif scene in ("kitchen", "bathroom"):
        locations.room(g, scene)
    elif scene == "school":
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
    decor.decorate(g, scene)
    for prop in props:
        m = (
            g.T(*prop["xyz"])
            @ g.R(1, prop.get("yaw", 0))
            @ g.S(*([prop.get("size", 1)] * 3))
        )
        if prop["model"] == "flashlight":
            flashlight(m)
        else:
            for obj, color, tex in model(prop["model"]):
                g.draw(obj, m, prop.get("color", color or "b7c3d1"), tex)
