"""One Thai dialogue line per beat. Explicit tags override keyword inference."""

import json, re, copy
from pathlib import Path
from .acting import emotion, reaction

SETS = {
    "market": "ร้านสะดวกซื้อ",
    "kitchen": "ห้องครัว",
    "bathroom": "ห้องน้ำ",
    "school": "โรงเรียน",
    "street": "ถนน",
    "home": "บ้าน",
    "warehouse": "โกดัง",
    "bedroom": "ห้องนอน",
}
TURN = {"waist": 45, "wrist_l": 45, "wrist_r": 45, "ankle_l": 30, "ankle_r": 30}
FLEX = {
    "elbow_l": "Left Arm",
    "elbow_r": "Right Arm",
    "knee_l": "Left Leg",
    "knee_r": "Right Leg",
}
POSES = {
    "sprint",
    "run",
    "cell",
    "shield",
    "beckon",
    "point",
    "reach",
    "wave",
    "up",
    "dead",
    "torch",
    "sleep",
    "",
}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def plan(text, cast, previous=None):
    previous = previous or {}
    state = dict(previous.get("locations", {}))
    roster = dict(previous.get("cast", {}))
    for name, details in roster.items():
        if cast.get(name) != details:
            raise ValueError(f"Continuity: changed cast for {name}")
    scene = previous.get("scene", "home")
    doors = dict(previous.get("doors", {}))
    clues = dict(previous.get("clues", {}))
    items = dict(previous.get("items", {}))
    for name in [*state, *items.values()]:
        if name not in roster:
            raise ValueError(f"Unknown character in previous state: {name}")
    if any(loc not in SETS for loc in state.values()):
        raise ValueError("Invalid previous location")
    beats = []
    # Split only at a known speaker label, never at a time like 09:30.
    labels = "|".join(map(re.escape, sorted(cast, key=len, reverse=True)))

    def dialogue():
        for line in text.splitlines():
            if line.lstrip().startswith("#"):
                continue
            prefix = re.match(r"^\s*\[[^\]]+\]\s*", line)
            start = prefix.end() if prefix else 0
            parts = re.split(
                r"\s+(?=(?:" + labels + r")\s*[:：])", line[start:].strip()
            )
            yield line[:start] + parts[0]
            yield from parts[1:]

    for raw in dialogue():
        raw = raw.strip()
        if not raw or raw.startswith("#"):
            continue
        tag = re.match(r"^\[([^\]]+)\]", raw)
        opts = {}
        if tag:
            for token in tag[1].split():
                key, sep, val = token.partition("=")
                if (
                    key in opts
                    or not val
                    or not sep
                    or key
                    not in (
                        "scene",
                        "pose",
                        "fx",
                        "camera",
                        "door",
                        "zombie",
                        "cut",
                        "sound",
                        "partner",
                        *FLEX,
                        *TURN,
                        "take",
                        "drop",
                        "mystery",
                        "resolve",
                        "face",
                    )
                ):
                    raise ValueError(token)
                opts[key] = val
            raw = raw[tag.end() :].strip()
        if raw.startswith("["):
            raise ValueError(raw)
        flex = {part: float(opts.pop(key)) for key, part in FLEX.items() if key in opts}
        if any(not 0 <= v <= 105 for v in flex.values()):
            raise ValueError("Joint flexion must be 0..105 degrees")
        for key, limit in TURN.items():
            if key in opts:
                angle = float(opts.pop(key))
                if not -limit <= angle <= limit:
                    raise ValueError(f"{key}: expected +/-{limit} degrees")
                flex[key] = angle
        if flex:
            opts["flex"] = flex
        for flag in ("cut", "zombie"):
            if opts.get(flag, "no") not in ("yes", "no"):
                raise ValueError(flag)
        who, sep, line = raw.replace("：", ":", 1).partition(":")
        if (
            sep
            and who not in cast
            and re.search(r"\d$", who)
            and re.match(r"^\d", line)
        ):
            sep = ""
        if not sep:
            who, line = "นนท์", raw
        who = who.strip()
        line = line.strip()
        if who not in cast or not line:
            raise ValueError(raw)
        inferred = next(
            (k for k, w in SETS.items() if w in line), state.get(who, scene)
        )
        scene = opts.get("scene", inferred)
        if scene not in SETS:
            raise ValueError(scene)
        if who in state and state[who] != scene and opts.get("cut") != "yes":
            raise ValueError(f"Continuity: {who} moved to {scene}, specify cut=yes")
        state[who] = scene
        roster[who] = copy.deepcopy(cast[who])
        if "partner" in opts:
            partner = opts["partner"]
            if partner not in cast or partner == who:
                raise ValueError("Invalid scene partner")
            if state.get(partner, scene) != scene and opts.get("cut") != "yes":
                raise ValueError("Missing partner transition")
            roster[partner] = copy.deepcopy(cast[partner])
            state[partner] = scene
        if "take" in opts:
            item = opts["take"]
            if item in items:
                raise ValueError(f"Already held by {items[item]}")
            items[item] = who
        if "drop" in opts:
            item = opts["drop"]
            if items.get(item) != who:
                raise ValueError(f"{who} does not hold {item}")
            del items[item]
        if "mystery" in opts:
            key = opts["mystery"]
            if key in clues:
                raise ValueError(f"Duplicate mystery {key}")
            clues[key] = line
        if "resolve" in opts:
            key = opts["resolve"]
            if key not in clues:
                raise ValueError(f"Unknown mystery {key}")
            del clues[key]
        if "door" in opts and scene not in (
            "home",
            "bedroom",
            "market",
            "kitchen",
            "bathroom",
        ):
            raise ValueError("No hinged door in this set")
        if scene in ("home", "bedroom", "market", "kitchen", "bathroom"):
            door = opts.setdefault("door", doors.get(scene, "closed"))
            doors[scene] = {"open": "opened", "close": "closed"}.get(door, door)
        face = opts.get("face", emotion(line))
        if (
            not re.fullmatch("[a-z]+", face)
            or not Path(f"assets/generated/faces/{face}.png").is_file()
        ):
            raise ValueError(face)
        pose = opts.get("pose", "torch" if "ไฟฉาย" in line else reaction(line))
        if pose not in POSES:
            raise ValueError(pose)
        if opts.get("door", "closed") not in ("open", "close", "closed", "opened"):
            raise ValueError("door")
        if opts.get("camera", "auto") not in (
            "auto",
            "wide",
            "close",
            "track",
            "pan",
            "low",
            "follow",
            "push",
        ):
            raise ValueError("camera")
        if opts.get("sound", "") not in ("", "knock", "phone", "slam"):
            raise ValueError("sound")
        fx = opts.get(
            "fx",
            (
                "rain"
                if "ฝน" in line
                else (
                    "flicker"
                    if "ไฟดับ" in line
                    else "fog" if scene == "street" else "none"
                )
            ),
        )
        if fx not in ("rain", "fog", "flicker", "none"):
            raise ValueError(fx)
        beats.append(
            dict(
                opts,
                scene=scene,
                who=who,
                text=line,
                fixed_face="face" in opts,
                fixed_pose="pose" in opts,
                face=face,
                pose=pose,
                fx=fx,
                zombie=opts.get("zombie", "yes" if "ซอมบี้" in line else "no"),
            )
        )
    if not beats:
        raise ValueError("Empty episode")
    return beats, dict(
        scene=scene, locations=state, cast=roster, doors=doors, clues=clues, items=items
    )
