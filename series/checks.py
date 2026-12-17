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
        if "voice" in p and not re.fullmatch(r"th-TH-[A-Za-z]+Neural", p["voice"]):
            raise ValueError("Invalid Thai voice")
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
            inspect_model(path)


def inspect_model(path):
    """Reject missing geometry or invalid containers without starting a renderer."""
    import struct, json

    if path.suffix.lower() == ".obj":
        vertices = 0
        triangles = 0
        with path.open(encoding="utf-8-sig") as stream:
            for row in stream:
                cols = row.partition("#")[0].split()
                if not cols:
                    continue
                if cols[0] == "v":
                    if len(cols) < 4 or not all(
                        math.isfinite(float(n)) for n in cols[1:4]
                    ):
                        raise ValueError(path)
                    vertices += 1
                elif cols[0] == "f":
                    ids = [int(v.split("/")[0]) for v in cols[1:]]
                    if len(set(ids)) < 3 or any(
                        v == 0 or abs(v) > vertices for v in ids
                    ):
                        raise ValueError(path)
                    triangles += len(ids) - 2
        if not triangles:
            raise ValueError(path)
    else:
        with path.open("rb") as stream:
            header = stream.read(20)
            if len(header) != 20:
                raise ValueError(path)
            magic, version, size, length, kind = struct.unpack("<4sIII4s", header)
            if (
                (magic, version, kind) != (b"glTF", 2, b"JSON")
                or size != path.stat().st_size
                or length > size - 20
            ):
                raise ValueError(path)
            doc = json.loads(stream.read(length))
            if not any(
                "POSITION" in p.get("attributes", {})
                for m in doc.get("meshes", [])
                for p in m.get("primitives", [])
            ):
                raise ValueError(path)
            if any(b.get("uri") for b in doc.get("buffers", [])):
                raise ValueError("Use a self-contained GLB")


def dependencies(timeline):
    paths = set()
    for shot in timeline["shots"]:
        if shot["extra"]:
            paths.add("assets/avatars_classic/dad/avatar.json")
            paths.add("assets/generated/faces/evil.png")
        if shot["pose"] == "run":
            paths.add("assets/sfx/step_tile_0.wav")
        if shot["sound"] == "slam" or shot.get("door") == "close":
            paths.add("assets/sfx/door_close_0.wav")
        paths.add("assets/generated/faces/" + shot["face"] + ".png")
        paths.add("assets/avatars_classic/" + shot["avatar"] + "/avatar.json")
        paths.update(x for x in shot["set_models"] if x != "flashlight")
    for name in ("neutral", "sleep", "talk", "shock"):
        paths.add("assets/generated/faces/" + name + ".png")
    for path in paths:
        if not Path(path).is_file():
            raise ValueError(f"Missing dependency: {path}")
    return sorted(paths)
