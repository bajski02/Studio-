"""Single local production path shared by batch, microphone and demo jobs."""

import json
from pathlib import Path

from pipeline import audio, rendering, storytelling, subtitles, transcription

DEFAULTS = dict(
    width=1080,
    character="Stevan",
    place="auto",
    action="auto",
    model="base.en",
    limit=0,
    intensity=1,
    captions="highlight",
    music="off",
    sfx=True,
)


def save(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf8")
    tmp.replace(path)


def run(source, dest, settings, progress=lambda *args: None, edit=None):
    dest = Path(dest)
    dest.mkdir(exist_ok=True, parents=True)
    opts = DEFAULTS | settings
    wav = dest / "clean.wav"
    master = dest / "voice.wav"
    cache = dest / "timings.json"
    if edit is None:
        progress(2, "Cleaning narration")
        seconds = audio.clean(source, wav, opts["limit"], master)
        progress(9, "Transcribing words")
        words = transcription.transcribe(wav, opts["model"])
        progress(19, "Timing mouth shapes")
        cues, engine = transcription.lips(wav, words)
        save(cache, [seconds, words, cues, engine])
        scenes = storytelling.plan(words, seconds, opts)
    else:
        progress(22, "Loading original timings")
        seconds, words, cues, engine = json.loads(cache.read_text(encoding="utf8"))
        scenes = json.loads((dest / "scenes.json").read_text(encoding="utf8"))
        index, place, action = edit
        target = scenes[index]
        target["variant"] += 1
        if place != "auto":
            target["place"] = place
        if action != "auto":
            target["action"] = action
        elif place == "auto":
            variants = ["explain", "think", "sit", "walk", "coffee"]
            old = target["action"]
            target["action"] = (
                variants[(variants.index(old) + 1) % len(variants)] if old in variants else "explain"
            )
    if opts["character"] == "Stevan Mini":
        for i, scene in enumerate(scenes):
            scene["mini"] = True
            scene["entrance"] = i == 0 or scene["place"] != scenes[i-1]["place"]
    if opts["character"] in ("Stevan", "Waist"):
        for i, scene in enumerate(scenes):
            scene["entrance"] = i == 0 or scene["place"] != scenes[i-1]["place"]
            if scene["action"] not in rendering.animation.graphite.ACTIONS:
                scene["action"] = "skeptical" if scene["action"] in ("wallet","balance","bill") else "nod"
    groups = subtitles.group(words)
    pieces = []
    for i, scene in enumerate(scenes):
        part = dest / f"piece{i:04}.mp4"
        if edit is None or i in (edit[0], edit[0]+1) or not part.is_file():

            def update(frac):
                pct = 26 + 66 * ((i + frac) / len(scenes) if edit is None else frac)
                progress(pct, f"Drawing scene {i + 1} of {len(scenes)}")

            update(0)
            rendering.render_segment(dest / "drawing.mp4", scene, cues, groups, opts, update)
            (dest / "drawing.mp4").replace(part)
        pieces.append(part)
    progress(94, "Mixing and checking playback")
    rendering.mux(pieces, master if master.exists() else wav, scenes, seconds, opts, dest)
    publish = storytelling.publish(scenes)
    subtitles.save_srt(groups, dest / "captions.srt")
    save(dest / "publish.json", publish)
    save(dest / "scenes.json", scenes)
    (dest / "publish.txt").write_text(
        publish["title"] + "\n\n" + publish["description"] + "\n\n" + " ".join(publish["hashtags"]),
        encoding="utf8",
    )
    return dict(seconds=seconds, scenes=scenes, publish=publish, lips=engine, model=opts["model"])
