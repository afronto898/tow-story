import argparse
import json
import shutil
from pathlib import Path
from . import __version__
from .checks import validate, dependencies
from .plan import plan, load
from .timeline import schedule, subtitles, frame_order


def main():
    p = argparse.ArgumentParser(description="Thai episodic production planner")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("script", type=Path)
    p.add_argument("output", type=Path, nargs="?")
    p.add_argument("--cast", default="series/cast.json")
    p.add_argument("--sets")
    p.add_argument("--previous")
    p.add_argument("--recordings", type=Path)
    p.add_argument("--tts", choices=["google", "edge"])
    p.add_argument("--plan-only", action="store_true")
    p.add_argument(
        "--simulate", action="store_true", help="Check the edit and export text only"
    )
    p.add_argument(
        "--cinema", action="store_true", help="Automatically stage plain Thai narration"
    )
    args = p.parse_args()
    cast = load(args.cast)
    sets = load(args.sets) if args.sets else {}
    previous = load(args.previous) if args.previous else {}
    text = args.script.read_text(encoding="utf-8-sig")
    from .screenplay import adapt, direct

    if args.cinema:
        text = adapt(text, cast, previous)
    beats, state = plan(text, cast, previous)
    validate(cast, sets)
    timeline = schedule(beats, cast, sets)
    data = dict(
        assets=dependencies(timeline),
        version=__version__,
        beats=beats,
        state=state,
        sets=sets,
        timeline=timeline,
    )
    if args.cinema:
        direct(beats, timeline)
    dest = args.output

    def save(name, value):
        (dest / name).write_text(
            json.dumps(value, indent=2, ensure_ascii=False), encoding="utf8"
        )

    if args.plan_only or args.simulate or not (args.recordings or args.tts):
        if args.simulate:
            data["simulation"] = dict(
                frames_checked=sum(1 for _ in frame_order(timeline)),
                media_written=False,
            )
        if dest:
            dest.mkdir(parents=True, exist_ok=False)
            save("plan.json", data)
            save("state.json", state)
            if args.simulate:
                (dest / "draft.srt").write_text(subtitles(timeline), encoding="utf8")
        else:
            print(json.dumps(data, indent=2, ensure_ascii=False))
        return
    if dest is None:
        p.error("Specify a fresh output directory")
    import numpy as np
    from . import audio

    if not shutil.which("ffmpeg"):
        p.error("Install FFmpeg")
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
        if b["pose"] == "sprint":
            b["actor_height"] = cast[b["who"]]["height"]
        clips.append(audio.score(b, v))
    timeline = schedule(beats, cast, sets, recorded=True)
    if args.cinema:
        direct(beats, timeline)
    data["timeline"] = timeline
    save("plan.json", data)
    (dest / "captions.srt").write_text(subtitles(timeline), encoding="utf8")
    track = np.concatenate(clips)
    if args.cinema:
        from .music import mix

        track = mix(track, timeline)
    audio.sf.write(dest / "audio.wav", track, audio.RATE)
    from .director import export

    export(dest, beats, cast, sets, timeline)
    if args.cinema:
        from .quality import verify

        save("quality.json", verify(dest, timeline))
    save("state.json", state)
    print(dest / "episode.mp4")


if __name__ == "__main__":
    main()
