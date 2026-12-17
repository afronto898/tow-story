"""Render the standalone chase as a vertical phone video."""

from pathlib import Path
from math import ceil
import subprocess
import numpy as np
import cv2
from .stunt import CUTS, DURATION
from .corridor import draw
from . import quality

FPS = 60


def polish(rgb):
    # Glare from practical lights, retaining the fine edges on faces.
    small = cv2.resize(rgb, (180, 320), interpolation=cv2.INTER_AREA)
    hot = cv2.subtract(small, (148, 147, 137, 0))
    light = cv2.addWeighted(
        cv2.GaussianBlur(hot, (9, 9), 2.1),
        0.47,
        cv2.GaussianBlur(hot, (31, 31), 8.1),
        0.79,
        0,
    )
    return cv2.addWeighted(rgb, 1.043, cv2.resize(light, (720, 1280)), 1, 1)


def export(folder):
    from .foley import score
    import json

    cv2.setNumThreads(1)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=False)
    score(folder / "sound.wav")
    command = [
        "ffmpeg",
        "-loglevel",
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
        str(folder / "sound.wav"),
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "veryfast",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        str(folder / "episode.mp4"),
    ]
    shots = [
        {"start": ceil(a * FPS), "end": ceil(b * FPS)} for a, b in zip(CUTS, CUTS[1:])
    ]
    frames = round(DURATION * FPS)
    with subprocess.Popen(command, stdin=subprocess.PIPE) as pipe:
        for i, shot in enumerate(shots):
            for n in range(shot["start"], shot["end"]):
                t = n / FPS
                rgb = polish(draw(t))
                if n == (shot["start"] + shot["end"]) // 2:
                    cv2.imwrite(str(folder / f"shot-{i:03}.jpg"), rgb[:, :, ::-1])
                pipe.stdin.write(rgb.tobytes())
            print("shot", i + 1, "/", len(shots), flush=True)
    if pipe.returncode:
        raise RuntimeError("FFmpeg failed")
    result = quality.verify(folder, dict(shots=shots, frames=frames))
    (folder / "quality.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    import sys

    export(sys.argv[1])
