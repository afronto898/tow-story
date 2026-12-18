"""Staging and frame-accurate video export."""

import subprocess
from math import sin
from PIL import Image, ImageDraw

from .timeline import FPS, frame_order
from .kinematics import blink_amount, travel, stabilized_camera, door_pose


def sprint_scene(b, person, j, t, props):
    """Run along a clear centre lane. Use beat time even across subtitle cuts."""
    from . import graphics as g, world, lens, blockcast, decor
    from .performance import sprint, sprint_beats

    h = person["height"]
    u = j / max(1, len(b["mouth"]) - 1)
    beat = u * sprint_beats((len(b["mouth"]) - 1) / FPS, h)
    step = 2.4
    p = sprint(beat, step * beat, lambda n: step * n)
    p.z = step * beat * h + (3 if b["scene"] == "bedroom" else 0)
    p.scale = h
    p.face = b["face"]
    p.blink = blink_amount(t)
    name = b["camera"]
    progress = stabilized_camera(u)
    if name == "pan":
        focus = decor.panorama(g, b["scene"], progress)
    else:
        if name == "close":
            name, progress = "push", 1
        if name not in lens.PRESETS:
            name = "follow"
        cam = lens.preset(name, p.x, p.z, h, progress)
        cam.apply(g)
        focus = cam.distance
    world.stage(b["scene"], 1.43 if b.get("door") == "opened" else 0, props)
    if b["zombie"] == "yes":
        foe = sprint(beat + 0.27, step * (beat + 0.27), lambda n: step * n)
        foe.x = -1.76
        foe.z = p.z - 3.5
        foe.face = "evil"
        foe.lean += 0.16
        for arm in foe.arms.values():
            arm.swing = 1.53 + 0.19 * sin(13 * t)
            arm.flex = 0.43
        g.shadow(foe.x, foe.z, 3.25)
        blockcast.player(foe, t, True)
    g.shadow(p.x, p.z, 3.25 * h)
    blockcast.player(p, t, avatar=person["avatar"], mouth=b["mouth"][j])
    return focus


def frame(b, person, j, start, idx, props):
    from . import decor, lens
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
    if pose == "sprint":
        sprint_scene(b, person, j, t, props)
    else:
        running = pose == "run"
        infected = b["zombie"] == "yes"
        camera = b["camera"]
        x = -1 if infected else 0
        z = 2 if b["scene"] == "bedroom" else 0
        grip = None
        yaw = 0
        if running:
            z += travel(u) * 3
            yaw = 0
        opening = {"open": travel(u), "close": 1 - travel(u), "opened": 1}.get(
            b.get("door"), 0
        )
        if b.get("door") in ("open", "close") and pose == "reach":
            x, z, side, target = door_pose(b["scene"], opening, person["height"])
            grip = side, target
            yaw = 3.14159265
        hcam = stabilized_camera(u)
        h = person["height"]
        if camera in lens.PRESETS:
            lens.preset(camera, x, z, h, hcam).apply(g)
        elif camera == "pan":
            decor.panorama(g, b["scene"], hcam)
        elif pose == "sleep":
            g.cam(0.8, 2.15, 8, 0.04, 0, 0.81)
        elif camera == "close":
            g.cam(
                x,
                4.05 * h,
                6.9 - hcam,
                0.28 if pose == "cell" else 0.22 * (-1) ** idx,
                z,
            )
        else:
            g.cam(
                x * 0.44,
                3.1,
                12.5 - hcam * 1.5 if infected else 10 - hcam,
                0.19 * sin(t),
                z,
                0.04,
                0.013 if running else 0,
            )
        world.stage(
            b["scene"],
            1.43 * opening,
            props,
        )
        if infected:
            g.kid("dad", 2.24, "evil", "dead", -0.35, -3 + 2.5 * u)
        g.kid(
            person["avatar"],
            x,
            b["face"],
            pose,
            yaw,
            z,
            scale=h,
            mouth=b["mouth"][j],
            blink=blink_amount(t, 0.58),
            waist=0 if grip else 0.15 * sin(3 * t),
            flex=b.get("flex"),
            progress=u,
            distance=3 if running else 0,
            grip=grip,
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
