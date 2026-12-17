"""Staging and frame-accurate video export."""

import subprocess
from math import sin
from PIL import Image, ImageDraw

from .timeline import FPS, frame_order


def frame(b, person, j, start, idx, props):
    from . import graphics as g, world

    g.t = t = (start + j) / FPS
    u = j / max(1, len(b["mouth"]) - 1)
    fx = b["fx"]
    g.f.clear(0.21, 0.32, 0.4)
    g.p["exposure"].value = (
        0.44 if fx == "flicker" and j % 47 in (5, 6, 10, 11, 12) else 1.0
    )
    g.p["haze"].value = {"fog": 0.92, "rain": 0.63}.get(fx, 0.18)
    pose = b["pose"]
    running = pose == "run"
    infected = b["zombie"] == "yes"
    camera = b["camera"]
    x = -1 if infected else 0
    z = 2 if b["scene"] == "bedroom" else 0
    if running:
        z += u * 3
    h = person["height"]
    if pose == "sleep":
        g.cam(0.8, 2.15, 8, 0.04, 0, 0.81)
    elif camera == "close":
        g.cam(x, 4.05 * h, 6.9 - u, 0.28 if pose == "cell" else 0.22 * (-1) ** idx, z)
    else:
        g.cam(
            x * 0.44,
            3.1,
            12.5 - u * 1.5 if infected else 10 - u,
            0.19 * sin(t),
            z,
            0.04,
            0.013 if running else 0,
        )
    world.stage(
        b["scene"],
        1.43 * {"open": u, "close": 1 - u, "opened": 1}.get(b.get("door"), 0),
        props,
    )
    if infected:
        g.kid("dad", 2.24, "evil", "dead", -0.35, -3 + 2.5 * u)
    g.kid(
        person["avatar"],
        x,
        b["face"],
        pose,
        0.15 * sin(3 * t),
        z,
        scale=h,
        mouth=b["mouth"][j],
        blink=(start + j) % 71 < 3,
        flex=b.get("flex"),
    )
    im = Image.frombytes(
        "RGB", (720, 1280), g.f.read(components=3), "raw", "RGB", 0, -1
    )
    d = ImageDraw.Draw(im, "RGBA")
    if fx == "rain":
        for n in range(175):
            px = (n * 139 - j * 7) % 720
            py = (n * 359 + j * (26 + n % 13)) % 1280
            d.line((px, py, px - 5, py + 22), fill=(190, 225, 255, 109), width=2)

    def title(text, y, size, color):
        layer = g.label(text, size, color)
        im.paste(layer, (0, y), layer)

    title(b["who"], 815, 38, "#ffc16a")
    if b["text"]:
        title(b["text"], 895, 55, "white")
    return im


def export(folder, beats, cast, sets, timeline):
    video = folder / "episode.mp4"
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "720x1280",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(folder / "audio.wav"),
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-movflags",
        "+faststart",
        str(video),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        last = -1
        for i, n, shot in frame_order(timeline):
            if shot["beat"] != last:
                last = shot["beat"]
                start = n
            b = dict(
                beats[last],
                camera=shot["camera"],
                pose=shot["pose"],
                face=shot["face"],
                text=(
                    shot["caption"]
                    if shot["caption_start"] <= n < shot["caption_end"]
                    else ""
                ),
            )
            if timeline.get("cinema"):
                from .cinematic import shoot

                im = shoot(b, cast, shot, n, n - start, i, sets)
            else:
                im = frame(
                    b, cast[b["who"]], n - start, start, i, sets.get(b["scene"], [])
                )
            if n == (shot["start"] + shot["end"]) // 2:
                im.save(folder / f"shot-{i:03}.jpg", quality=90)
            proc.stdin.write(im.tobytes())
    if proc.returncode:
        raise RuntimeError("Video export failed")
