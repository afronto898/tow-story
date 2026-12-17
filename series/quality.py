"""Reject invalid or empty exports before marking production complete."""

import json, subprocess
from pathlib import Path


def verify(folder, timeline):
    import numpy as np
    from PIL import Image

    folder = Path(folder)
    video = folder / "episode.mp4"
    info = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(video)]
        )
    )
    streams = {item["codec_type"]: item for item in info["streams"]}
    if not {"audio", "video"} <= streams.keys():
        raise ValueError("Stream missing")
    v = streams["video"]
    if int(v["nb_frames"]) != timeline["frames"] or (v["width"], v["height"]) != (
        720,
        1280,
    ):
        raise ValueError("Frame mismatch")
    if abs(float(v["duration"]) - float(streams["audio"]["duration"])) > 0.12:
        raise ValueError("Audio drift")
    for i in range(len(timeline["shots"])):
        with Image.open(folder / f"shot-{i:03}.jpg") as im:
            if np.asarray(im.convert("L"))[:800].std() < 5:
                raise ValueError(f"Check blank shot {i}")
    subprocess.run(
        ["ffmpeg", "-xerror", "-v", "error", "-i", str(video), "-f", "null", "-"],
        check=True,
    )
    return dict(
        frames=int(v["nb_frames"]),
        seconds=float(v["duration"]),
        shots=len(timeline["shots"]),
    )
