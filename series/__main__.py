import argparse, json, shutil
from pathlib import Path
from .checks import validate
from .plan import plan, load


def main():
    p = argparse.ArgumentParser(description="Thai episodic short film compiler")
    p.add_argument("script", type=Path)
    p.add_argument("output", type=Path, nargs="?")
    p.add_argument("--cast", default="series/cast.json")
    p.add_argument("--sets")
    p.add_argument("--previous")
    p.add_argument("--recordings", type=Path)
    p.add_argument("--tts", choices=["google", "edge"])
    p.add_argument("--plan-only", action="store_true")
    args = p.parse_args()
    cast = load(args.cast)
    sets = load(args.sets) if args.sets else {}
    beats, state = plan(
        args.script.read_text(encoding="utf8"),
        cast,
        load(args.previous) if args.previous else None,
    )
    validate(cast, sets)
    data = dict(beats=beats, state=state, sets=sets)
    if args.plan_only or not (args.recordings or args.tts):
        result = json.dumps(data, indent=2, ensure_ascii=False)
        if args.output:
            args.output.mkdir(parents=True, exist_ok=False)
            for key, value in [("plan", data), ("state", state)]:
                (args.output / f"{key}.json").write_text(
                    json.dumps(value, indent=2, ensure_ascii=False), encoding="utf8"
                )
        else:
            print(result)
        return
    if args.output is None:
        p.error("Specify a fresh output directory")
    import numpy as np
    from . import audio

    if not shutil.which("ffmpeg"):
        p.error("Install FFmpeg")
    dest = args.output
    dest.mkdir(parents=True, exist_ok=False)
    clips = []
    for i, b in enumerate(beats):
        path = args.recordings / f"{i:03}.wav" if args.recordings else None
        if path and path.exists():
            v = audio.voice(path)
        elif args.tts:
            v = audio.synth(b["text"], cast[b["who"]], dest / f"{i:03}.mp3", args.tts)
        else:
            raise FileNotFoundError(path)
        clips.append(audio.score(b, v))

    def save(name, data):
        (dest / name).write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8"
        )

    save("plan.json", beats)
    audio.sf.write(dest / "audio.wav", np.concatenate(clips), audio.RATE)
    from .director import export

    export(dest, beats, cast, sets)
    save("state.json", state)
    print(dest / "episode.mp4")


if __name__ == "__main__":
    main()
