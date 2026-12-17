"""Timing functions shared by cinematography and acting."""

from math import sin, pi


def smooth(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def gaze(u, direction):
    # Eyes lead the head, the torso follows and catches up.
    eye = direction * smooth(u * 8)
    head = direction * 0.75 * smooth((u - 0.06) * 4)
    body = direction * 0.52 * smooth((u - 0.19) * 2.3)
    return body, head - body, round(2 * (eye - head) * direction**2 + direction * 0.3)


def visemes(text, levels):
    """Approximate Thai lip shapes, distributing letters across voiced frames."""
    letters = [c for c in text if c.isalpha() or c in "ุูิีึืั"]
    voiced = sum(bool(v) for v in levels)
    out = []
    i = 0
    for v in levels:
        if not v or not letters:
            out.append(v)
            continue
        c = letters[i * len(letters) // voiced]
        i += 1
        if c in "บปพมภ":
            v = 0
        elif c in "โุูอว":
            v = 3
        elif c in "ีิเแไใ":
            v = 4
        elif c in "าอะั":
            v = 2
        out.append(v)
    return out


def gait(phase, speed):
    swing = sin(phase)
    return swing * speed, max(0, abs(swing) - 0.25) * 0.37 * speed, 0.19 * speed
