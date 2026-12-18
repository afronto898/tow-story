"""Offline CC0 effects. Planning and catalogue search need only the standard library."""

import argparse
from functools import lru_cache
import io
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1] / "assets" / "sfx" / "cc0"
# These are specific takes. A category search can find more variations.
ALIASES = {
    "ซอมบี้": "fx45634_001",
    "คำราม": "fx2805_001",
    "ผี": "fx19229_006",
    "หอบ": "fx114681_001",
    "หัวใจ": "fx2316_001",
    "ฝน": "fx119867_006",
    "ฟ้าร้อง": "fx124674_093",
    "ไซเรน": "fx28204_001",
    "กุญแจ": "fx118259_006",
    "ไขกุญแจ": "fx118259_013",
    "กระจกแตก": "fx143263_011",
    "เปิดประตู": "fx20274_011",
    "ปิดประตู": "fx20274_001",
    "รถ": "fx114687_001",
    "ลงพื้น": "fx15161_001",
    "เหวี่ยง": "fx5630_001",
    "ฝีเท้า": "fx37516_007",
    "กระดิ่ง": "fx117889_001",
}
CLASSIC = ("knock", "phone", "slam")


@lru_cache(maxsize=1)
def catalog():
    return json.loads((ROOT / "catalog.json").read_text(encoding="utf8"))


def cues(spec):
    """Parse ids or Thai aliases, each with an optional offset in seconds."""
    if not spec or spec in CLASSIC:
        return []
    sounds = catalog()["clips"]
    result = []
    for cue in spec.split("+"):
        key, sep, sec = cue.partition("@")
        key = ALIASES.get(key, key)
        if key not in sounds or (
            sep and not re.fullmatch(r"[0-9]{1,4}(?:\.[0-9]{1,3})?", sec)
        ):
            raise ValueError(f"Invalid sound cue {cue!r}")
        result.append((key, float(sec or 0)))
    return result


def member(key, info):
    return f"sounds/{info['group']}/{key}.mp3"


def mp3(key):
    info = catalog()["clips"][key]
    with zipfile.ZipFile(ROOT / info["pack"]) as bundle:
        return bundle.read(member(key, info))


@lru_cache(maxsize=32)
def samples(key, rate):
    import numpy as np
    import soundfile as sf
    from math import gcd
    from scipy.signal import resample_poly

    data, src = sf.read(io.BytesIO(mp3(key)), dtype="float32")
    d = gcd(rate, src)
    wave = resample_poly(data, rate // d, src // d)
    wave = wave / max(0.05, float(np.max(np.abs(wave))))
    wave.setflags(write=False)
    return wave


def layer(track, rate, spec, gain=0.17):
    """In-place beat mix. Never move a subtitle or extend the narration."""
    import numpy as np

    for key, second in cues(spec):
        start = round(second * rate)
        if start >= len(track):
            raise ValueError(f"{key} at {second}s is outside this beat")
        wave = samples(key, rate)
        n = min(len(wave), len(track) - start)
        clip = wave[:n] * gain
        if n < len(wave):
            fade = min(n, round(rate * 0.035))
            clip[-fade:] *= np.linspace(1, 0, fade)
        track[start : start + n] += clip


def search(query):
    data = catalog()
    parts = query.casefold().split()
    direct = ALIASES.get(query)
    if direct:
        yield direct
    for key, info in data["clips"].items():
        text = " ".join(
            (
                key,
                info["title"],
                info["source"],
                info["group"],
                data["groups"][info["group"]],
                data["sources"][info["source"]],
            )
        ).casefold()
        if key != direct and all(t in text for t in parts):
            yield key


def player(directory):
    """Build a local, searchable folder from the packaged MP3s."""
    data = catalog()
    directory.mkdir(parents=True, exist_ok=False)
    payload = (
        json.dumps(data, ensure_ascii=False)
        .replace("<", r"\u003c")
        .replace(">", r"\u003e")
    )
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf8")
    (directory / "index.html").write_text(
        template.replace("__SOUNDBANK__", payload), encoding="utf8"
    )
    from contextlib import ExitStack

    with ExitStack() as stack:
        packs = {}
        for key, clip in data["clips"].items():
            pack = clip["pack"]
            if pack not in packs:
                packs[pack] = stack.enter_context(zipfile.ZipFile(ROOT / pack))
            path = member(key, clip)
            target = directory / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(packs[pack].read(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="?", default="")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument(
        "--export", type=Path, help="Write one exact ID or Thai alias to a new MP3"
    )
    parser.add_argument(
        "--player", type=Path, help="Build the offline player in a new folder"
    )
    args = parser.parse_args()
    if args.player:
        player(args.player)
        return
    data = catalog()
    if args.export:
        key = ALIASES.get(args.query, args.query)
        if key not in data["clips"] or args.export.suffix.lower() != ".mp3":
            parser.error("Use an exact sound ID and .mp3 output")
        blob = mp3(key)
        with args.export.open("xb") as out:
            out.write(blob)
        return
    found = list(search(args.query))
    print(f"{len(found)} matches")
    for key in found[: args.limit]:
        clip = data["clips"][key]
        print(
            f"{key}  {clip['seconds']:6.2f}s  {clip['group']:9}  {clip['title']}  {clip['source']}"
        )


if __name__ == "__main__":
    main()
