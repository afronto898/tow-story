"""Shared offline and production edit decisions. End frames are exclusive."""

import re
import unicodedata
from pathlib import Path
from .acting import emotion, reaction

FPS = 24
LIMIT = 26
BREAKS = re.compile(
    r"\s+|[!?。…]+|(?=แล้ว|แต่|เพราะ|ก่อนที่|ทันใด|จากนั้น|จนกระทั่ง|ระหว่าง)"
)


def clusters(text):
    groups = []
    for c in text:
        if groups and (
            unicodedata.category(c).startswith("M")
            or c in "ำะาิๆ"
            or groups[-1][-1] in "เแโใไ"
        ):
            groups[-1] += c
        else:
            groups.append(c)
    return groups


def split_text(text):
    """Keep original slices, preferring punctuation and clause boundaries."""
    result = []
    for sentence in re.split(r"(?<=[!?。…])(?=[^!?。…])", text):
        parts = clusters(sentence)
        while len(parts) > LIMIT:
            prefix = "".join(parts[:LIMIT])
            offsets = {m.end() for m in BREAKS.finditer(prefix)}
            pos = 0
            cut = LIMIT
            for i, group in enumerate(parts[:LIMIT], 1):
                pos += len(group)
                if i >= LIMIT // 2 and pos in offsets:
                    cut = i
            result.append("".join(parts[:cut]))
            parts = parts[cut:]
        if parts:
            suffix = "".join(parts)
            if result and not suffix.strip():
                result[-1] += suffix
            elif suffix.strip():
                result.append(suffix)
    return result


def camera_for(b, pose, index):
    if b.get("camera", "auto") != "auto":
        return b["camera"]
    if pose == "sprint":
        return "follow"
    if pose == "run":
        return "track"
    if (
        b["zombie"] == "yes"
        or pose in ("sleep", "torch", "reach", "point", "wave", "up")
        or b.get("door") in ("open", "close", "opened")
    ):
        return "wide"
    return "wide" if index % 2 else "close"


def cue(b):
    if "sound" in b:
        return b["sound"]
    if "เคาะ" in b["text"]:
        return "knock"
    if "โทรศัพท์ดัง" in b["text"] or "สายเข้า" in b["text"]:
        return "phone"
    if b.get("door") == "close":
        return "slam"
    return None


def schedule(beats, cast, sets, *, recorded=False):
    shots = []
    cursor = 0
    warnings = []
    for i, b in enumerate(beats):
        who = b["who"]
        actor = cast[who]
        sound = cue(b)
        if sound:
            b["sound"] = sound
        lead = round(FPS * (0.98 if sound == "knock" else 0.22))
        lines = split_text(b["text"])
        weights = [max(4, len(clusters(s.strip()))) for s in lines]
        total = sum(weights)
        frames = (
            len(b["mouth"])
            if recorded
            else lead + 6 + sum(max(24, round(w * FPS / 12)) for w in weights)
        )
        spoken = frames - lead - 6
        if spoken < len(lines):
            raise ValueError(f"Audio too short at beat {i}")
        start = cursor
        used = 0
        for k, (line, w) in enumerate(zip(lines, weights)):
            used += w
            boundary = (
                cursor + lead + k + 1 + round((spoken - len(lines)) * used / total)
            )
            end = cursor + frames if k == len(lines) - 1 else boundary
            caption_start = start if k else start + lead
            if boundary - caption_start < 0.6 * FPS:
                warnings.append(f"Brief caption at shot {len(shots)}")
            pose = (
                b["pose"]
                if b.get("fixed_pose") or len(lines) == 1
                else ("torch" if "ไฟฉาย" in line else reaction(line))
            )
            face = (
                b["face"] if b.get("fixed_face") or len(lines) == 1 else emotion(line)
            )
            if not Path(f"assets/generated/faces/{face}.png").is_file():
                raise ValueError(face)
            if len(clusters(line.strip())) > 22:
                warnings.append(f"Check caption width at shot {len(shots)}")
            if b.get("camera") == "close" and (
                pose in ("torch", "reach", "run", "sprint") or b["zombie"] == "yes"
            ):
                warnings.append(
                    f"Close shot may hide prop or action at shot {len(shots)}"
                )
            prop = {"torch": "flashlight", "cell": "phone"}.get(pose)
            shots.append(
                dict(
                    beat=i,
                    who=who,
                    avatar=actor["avatar"],
                    scene=b["scene"],
                    start=start,
                    end=end,
                    caption=line.strip(),
                    caption_start=caption_start,
                    caption_end=boundary,
                    camera=camera_for(b, pose, k),
                    pose=pose,
                    face=face,
                    fx=b["fx"],
                    hand_prop=prop,
                    door=b.get("door"),
                    set_models=[p["model"] for p in sets.get(b["scene"], [])],
                    voice=actor.get("voice", "th-TH-NiwatNeural"),
                    pitch=actor["pitch"],
                    sound=sound if not k else None,
                    extra="dad" if b["zombie"] == "yes" else None,
                )
            )
            start = end
        cursor += frames
    return dict(
        fps=FPS,
        frames=cursor,
        timing="audio-fit" if recorded else "estimated",
        shots=shots,
        warnings=warnings,
    )


def subtitles(timeline):
    def stamp(frame):
        ms = round(1000 * frame / timeline["fps"])
        m, ms = divmod(ms, 60000)
        h, m = divmod(m, 60)
        return f"{h:02}:{m:02}:{ms//1000:02},{ms%1000:03}"

    return "".join(
        f"{i}\n{stamp(s['caption_start'])} --> {stamp(s['caption_end'])}\n{s['caption']}\n\n"
        for i, s in enumerate(timeline["shots"], 1)
    )


def frame_order(timeline):
    cursor = 0
    for index, s in enumerate(timeline["shots"]):
        if (
            not cursor
            == s["start"]
            <= s["caption_start"]
            < s["caption_end"]
            <= s["end"]
        ):
            raise ValueError(f"Invalid timing for shot {index}")
        for frame in range(cursor, s["end"]):
            yield index, frame, s
        cursor = s["end"]
    if cursor != timeline["frames"]:
        raise ValueError("Frame count mismatch")
