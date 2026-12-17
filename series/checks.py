"""Validate scene and cast manifests before starting any external task."""

import math, re
from pathlib import Path
from .plan import SETS, load


def validate(cast, sets):
    for name, p in cast.items():
        avatar = p["avatar"]
        if not name or not re.fullmatch("[a-zA-Z0-9_-]+", avatar):
            raise ValueError(name)
        if not (0.65 <= p["height"] <= 1.3 and 0.6 <= p["pitch"] <= 1.5):
            raise ValueError(name)
        folder = Path("assets/avatars_classic") / avatar
        data = load(folder / "avatar.json")
        if data["rig"] != "R6":
            raise ValueError(avatar)
        for part in [*data["parts"].values(), *data["accessories"]]:
            if part["texture"] and not (folder / part["texture"]).is_file():
                raise ValueError(f"Missing texture for {name}")
    for scene, props in sets.items():
        if scene not in SETS:
            raise ValueError(scene)
        for prop in props:
            xyz = prop["xyz"]
            if (
                len(xyz) != 3
                or not all(math.isfinite(v) for v in [*xyz, prop.get("yaw", 0)])
                or not 0 < prop.get("size", 1) <= 100
            ):
                raise ValueError("Invalid transform")
            if not re.fullmatch("[0-9a-fA-F]{6}", prop.get("color", "ffffff")):
                raise ValueError("color")
            if prop["model"] == "flashlight":
                continue
            path = Path(prop["model"])
            if path.suffix.lower() not in (".glb", ".obj") or not path.is_file():
                raise ValueError(path)
