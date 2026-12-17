"""Camera coverage for the Thai action director."""

from math import pi, sin, cos, exp
from PIL import ImageDraw
from . import decor, lens
from . import graphics as g, world, locations, optics
from .motion import smooth, gaze
from .behavior import roll, fragments
from .timeline import FPS
from .kinematics import blink_amount, travel, door_pose, stabilized_camera


def shoot(b, cast, s, n, j, idx, sets):
    g.t = t = n / FPS
    u = (n - s["start"]) / max(1, s["end"] - s["start"] - 1)
    h = stabilized_camera(u)
    act = s["action"]
    market = b["scene"] == "market"
    rain = b["fx"] == "rain"
    flash = (
        0.6
        if rain and n % 78 in (4, 5, 9)
        else (
            -0.51
            if (act == "mimic" or b["fx"] == "flicker") and n % 27 in (1, 2, 6)
            else 0
        )
    )
    optics.begin(t, True, flash)
    person = cast[b["who"]]
    name = person["avatar"]
    mouth = b["mouth"][j]

    def hero(x=0, z=0, yaw=0, face=None, pose="", **kwargs):
        if pose == "run" and "distance" not in kwargs:
            kwargs["distance"] = 3
            z += travel(u) * 3
            kwargs["waist"] = yaw
            yaw = 0
        g.kid(
            name,
            x,
            face or b["face"],
            pose,
            yaw,
            z,
            scale=person["height"],
            mouth=mouth,
            blink=blink_amount(t, 0.58),
            flex=b.get("flex"),
            progress=u,
            **kwargs
        )

    def stage(opening=0):
        world.stage(b["scene"], opening * 1.43, sets.get(b["scene"], []))

    focus = 7
    if act == "sprint":
        from .director import sprint_scene

        focus = sprint_scene(b, person, j, t, sets.get(b["scene"], []))
    elif act == "car":
        g.cam(3.55, 2.16, 9, -0.72, -1, 0.16)
        g.road(h * 1.32)
        decor.decorate(g, "street")
        hero(1.47, 1, 0.91, "worried", "reach")
    elif act == "chase":
        z = -4 + 6 * travel(u)
        focus = 11
        if s["camera"] in lens.PRESETS:
            cam = lens.preset(s["camera"], -0.81, z, person["height"], h)
            cam.apply(g)
            focus = cam.distance
        else:
            g.cam(0, 3.35, 11.6 - 2 * h, 0.105 * sin(t * 3), z, 0.02, 0.019)
        stage()
        for model, (x, pz, a) in zip(("dad", "gary", "dex"), s["path"][n - s["start"]]):
            g.kid(model, x, "evil", "dead", a, pz)
        body, head, eyes = gaze(u, -1)
        hero(-0.81, z, 0, "terror", "run", head=head, eyes=eyes, distance=6, waist=body)
    elif act == "turn":
        focus = 18
        g.cam(0, 3.85, 19 - 3 * h, 0.12, -8, 0.02, 0.012)
        g.road()
        decor.decorate(g, "street")
        for model, (x, z, a) in zip(("dad", "gary", "dex"), s["path"][n - s["start"]]):
            g.kid(model, x, "evil", "dead", a, z, head=-0.25 * (1 - h))
    elif act == "can":
        x, angle = roll(u)
        focus = 4
        g.cam(x, 0.62, 4.24 - 0.62 * u, 0.28, 1.14, 0.1)
        stage()
        hero(0, 0, 0, "shock")
        locations.tin(g, x, 1.15, angle)
    elif act in ("radio", "transmit"):
        focus = 5.6
        g.cam(0, 3.7, 6.8 - h * 1.6, 0.38 - 0.5 * u, 0, 0.18, 0.005)
        stage()
        locations.counter(g, n % 7 < 4)
    elif act == "establish":
        focus = 13
        g.cam(0, 3.97, 14.4 - h * 3, 0.12 - 0.24 * u, -4, 0.04)
        stage(0.94)
    elif act == "enter":
        z = -5.8 + 6.5 * travel(u)
        focus = 10
        g.cam(0, 3, 10, 0.16, z, 0.05, 0.022)
        stage(1)
        hero(0, z, 0, "terror", "run", distance=6.5)
    elif (
        act == "shut"
        and b["scene"] in ("home", "market", "kitchen", "bedroom", "bathroom")
    ) or (b.get("door") in ("open", "close") and b["pose"] == "reach"):
        fraction = travel(j / max(1, len(b["mouth"]) - 1))
        opening = fraction if b.get("door") == "open" else 1 - fraction
        x, z, side, target = door_pose(b["scene"], opening, person["height"])
        g.cam(x + side * 0.75, 3.5, 9 - h, -side * 0.42, z - 0.5)
        stage(opening)
        hero(x, z, pi, "shock", "reach", grip=(side, target))
    elif act == "hide" and "หายใจ" in s["caption"]:
        focus = 5
        g.cam(1.53, 3.94, 5.21 - 0.45 * h, -0.23, 0, 0.02)
        stage()
        hero(1.58, 0, -0.19, "worried", lean=0.25, breath=1)
    elif act == "hide":
        g.cam(1.45, 3.28, 8.72 - 1.2 * h, -0.28, 0, 0.22)
        stage()
        hero(1.58, 0, -0.53, "worried", lean=0.32, breath=0.93)
    elif act == "listen" and "ชั้น" in s["caption"]:
        focus = 5
        g.cam(2.96, 4, 7 - 1.45 * h, -0.05, -2)
        stage()
        g.kid("red", -0.7, "worried", "", 2.49, 1.1, head=0.48)
    elif act == "mimic":
        focus = 6
        g.cam(2.22, 4.36, 6.2 - h, 0.07, -2)
        g.p["exposure"].value = 0.65
        stage()
        g.kid(
            name,
            3.75 - 1.86 * h,
            "evil",
            "",
            -0.22,
            -2.45,
            scale=person["height"],
            mouth=mouth,
        )
    elif act == "break":
        g.cam(0, 2, 10, 0)
        stage()
        for x, y, z in fragments(u):
            g.box(g.I, x, y, z, 0.24, 0.4, 0.28, "ff9752", t * 5)
    elif act == "fall":
        g.cam(0, 2.18, 10, 0.69, 0, 0.4)
        stage()
        hero(fall=smooth(u * 1.45) * pi * 0.5)
    elif b.get("partner"):
        focus = 14
        g.cam(0, 3.25, 14.8 - 0.7 * h, 0.12)
        stage()
        hero(-2, 0, 0.56, head=0.31, eyes=1)
        friend = cast[b["partner"]]
        g.kid(
            friend["avatar"],
            2,
            "shock" if u > 0.55 else "neutral",
            "",
            -0.22,
            head=-0.35,
            eyes=-1,
            scale=friend["height"],
        )
    else:
        body, head, eyes = gaze(u, -1 if idx % 2 else 1)
        if act == "reveal":
            body, head, eyes = 0.15 * (1 - h), -0.21 * (1 - h), 0
        d = (
            6.21 - 1.42 * h
            if act == "reveal"
            else (
                8.46 - 2 * h
                if act == "listen"
                else 6.85 - 0.72 * h if s["camera"] == "close" else 10.84
            )
        )
        if s["camera"] in lens.PRESETS:
            cam = lens.preset(s["camera"], 0, 0, person["height"], h)
            cam.apply(g)
            focus = cam.distance
        elif s["camera"] == "pan":
            focus = decor.panorama(g, b["scene"], h)
        else:
            focus = d
            g.cam(
                0,
                4.31 if act in ("listen", "reveal", "call") else 3.56,
                d,
                0.23 * sin(idx + 0.94 * u),
                0,
                0.02,
                0.012 if act == "reveal" else 0,
            )
        stage()
        hero(
            yaw=0,
            waist=body,
            face=(
                "terror"
                if act == "reveal"
                else "sus" if act in ("listen", "call") else b["face"]
            ),
            pose="" if act in ("call", "listen") else b["pose"],
            head=head,
            eyes=eyes,
            breath=0.6,
        )
    if act == "mimic" or (act == "hide" and "หายใจ" not in s["caption"]):
        x = 3.27 if act == "mimic" else 2.57
        for k in range(5):
            g.box(g.I, x, 1.15 * k + 1, 1.25, 1.16, 0.15, 1.2, "ecdaae")
            g.box(
                g.I, x, 1.15 * k + 1.54, 1.25, 0.87, 0.93, 0.9, locations.stock(1, k, 2)
            )
            g.box(g.I, x, 1.15 * k + 1.67, 1.72, 0.56, 0.25, 0.05, "fff9d6")
    im = optics.finish(t, focus, rain or act == "turn", act in ("chase", "enter"), True)

    def text(line, y, size, color):
        layer = g.label(line, size, color)
        im.paste(layer, (0, y), layer)

    if b["text"]:
        text(b["text"], 917, 54, "#ffdb8b" if act in ("transmit", "mimic") else "white")
    if act == "transmit":
        text("เจมส์   ทางวิทยุ", 831, 36, "#67eadd")
    return im
