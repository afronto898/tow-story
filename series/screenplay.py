"""Rule-based director for Thai action phrases. No network or GPU is needed."""

import re
from .locations import route
from .behavior import trajectory
from .motion import visemes

RULES = [
    ("car", ("เปิดประตูรถ", "ลงจากรถ")),
    ("turn", ("หันมาพร้อม", "พวกมันหัน", "หันตามเสียง")),
    ("can", ("กระป๋อง", "กลิ้ง")),
    ("radio", ("วิทยุ", "เคาน์เตอร์")),
    ("mimic", ("เสียงปริศนา", "เลียนเสียง")),
    ("reveal", ("เสียงผม", "เสียงตัวเอง")),
    ("listen", ("ได้ยิน", "คนที่ตอบ", "บางอย่าง", "กลับอยู่หลังชั้น")),
    ("hide", ("หลบหลัง", "หอบ", "กลั้นหายใจ", "ซ่อน")),
    ("shut", ("ปิดประตู", "ล็อกประตู")),
    (
        "enter",
        ("เข้าไปหลบ", "พุ่งเข้า", "เข้าไปหลบ", "เข้าร้าน", "วิ่งเข้า", "เข้าไปใน"),
    ),
    ("chase", ("วิ่งหนี", "กลางสายฝน", "วิ่งฝ่า")),
    ("establish", ("ร้านสะดวกซื้อ", "หน้าร้าน")),
    ("fall", ("ล้ม", "สะดุด")),
    ("break", ("แตกกระจาย", "แตกเป็นชิ้น")),
    ("call", ("กระซิบ", "อยู่ไหน", "โทรหา")),
]


def action(text):
    return next((k for k, words in RULES if any(w in text for w in words)), "reaction")


def adapt(text, cast, previous=None):
    scene = (previous or {}).get("scene", "street")
    output = []
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw.lstrip().startswith("["):
            output.append(raw)
            explicit = re.search(r"scene=(\w+)", raw)
            if explicit:
                scene = explicit[1]
            continue
        speaker, sep, line = raw.partition(":")
        if not sep:
            speaker, line = "นนท์", raw
        speaker = speaker.strip()
        if speaker not in cast:
            raise ValueError(speaker)
        for phrase in re.split(
            r"[,，;]+|\s+(?=เข้าไปหลบ|หอบ|แล้วพบ|แล้วปิด|ก่อนจะ|จากนั้น)", line.strip()
        ):
            if not phrase.strip():
                continue
            act = action(phrase)
            if act in ("car", "chase"):
                scene = "street"
            elif act in ("establish", "enter") or "ร้านสะดวกซื้อ" in phrase:
                scene = "market"
            elif "โรงเรียน" in phrase:
                scene = "school"
            elif "บ้าน" in phrase:
                scene = "home"
            pose = {
                "chase": "run",
                "enter": "run",
                "shut": "reach",
                "fall": "shield",
            }.get(act)
            extra = " pose=" + pose if pose else ""
            if scene == "street":
                extra += " fx=rain"
            if act == "shut":
                extra += " door=close"
            output.append(f"[scene={scene} cut=yes{extra}] {speaker}: {phrase.strip()}")
    return "\n".join(output)


def direct(beats, timeline):
    prior = None
    for idx, b in enumerate(beats):
        act = action(b["text"])
        if b["who"] == "เสียงปริศนา":
            act = "mimic"
        elif b["who"] == "เจมส์" and prior == "radio":
            act = "transmit"
        if b["pose"] == "sprint":
            act = "sprint"
        b["action"] = act
        if "mouth" in b:
            b["mouth"] = visemes(b["text"], b["mouth"])
        prior = act
    last = None
    for shot in timeline["shots"]:
        b = beats[shot["beat"]]
        act = b["action"]
        shot["action"] = act
        shot["route"] = route(last or b["scene"], b["scene"])
        last = b["scene"]
        shot["lens"] = {
            "turn": "group",
            "chase": "pursuit",
            "can": "insert",
            "radio": "insert",
            "mimic": "pov",
            "hide": "high",
            "listen": "over-shoulder",
            "reveal": "push-in",
            "transmit": "radio",
        }.get(act, shot["camera"])
        if shot["camera"] in ("follow", "low", "push") and act in (
            "chase",
            "listen",
            "call",
            "reaction",
            "reveal",
        ):
            shot["lens"] = shot["camera"]
        if b.get("partner"):
            if act not in ("reaction", "call", "listen", "reveal"):
                raise ValueError("partner requires dialogue")
            shot["lens"] = "two-shot"
        if act in ("chase", "turn"):
            shot["actors"] = ["dad", "gary", "dex"]
            shot["path"] = trajectory(shot["end"] - shot["start"], act == "turn")
        if act in ("radio", "transmit"):
            shot["set_models"].append("counter_radio")
        if act == "can":
            shot["set_models"].append("rolling_can")
    timeline["cinema"] = True
    timeline["checks"] = preflight(timeline)
    return timeline


def preflight(timeline):
    from .timeline import frame_order
    from math import dist, isfinite
    from pathlib import Path

    checked = sum(1 for _ in frame_order(timeline))
    for shot in timeline["shots"]:
        for name in shot.get("actors", []):
            if not (Path("assets/avatars_classic") / name / "avatar.json").is_file():
                raise ValueError(name)
        for group in shot.get("path", []):
            for i, a in enumerate(group):
                if not all(map(isfinite, a)):
                    raise ValueError("Non-finite transform")
                if any(dist(a[:2], b[:2]) < 3.60 for b in group[:i]):
                    raise ValueError("Crowd collision")
    return {"frame_count": checked, "spacing": "ok"}
