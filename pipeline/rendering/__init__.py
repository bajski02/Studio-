"""Stream RGB frames to FFmpeg, caching independent segments for scene retakes."""

import os
import subprocess
import wave
from bisect import bisect_right
from operator import itemgetter
from pathlib import Path

import numpy as np

from pipeline import animation, subtitles
from pipeline.animation import mini

FPS = 30


def effects(scenes, seconds, dest):
    # Very short original foley: paper rustle, contact and phone taps.
    rate = 24000
    track = np.zeros(round(seconds * rate), dtype=np.float32)
    rng = np.random.default_rng(81)
    for scene in scenes:
        a = scene["action"]
        if a not in ("bill", "wallet", "balance", "luggage", "sandwich", "passport", "basketball"):
            continue
        at = round((scene["start"] + 0.23) * rate)
        clip = track[at : at + int(0.18 * rate)]
        t = np.arange(len(clip)) / rate
        noise = rng.normal(size=len(t))
        if a in ("bill", "wallet", "passport"):
            clip += 0.016 * np.sin(np.pi * t / 0.18) ** 2 * noise
        else:
            f = 445 if a == "balance" else 112
            clip += 0.09 * np.exp(-35 * t) * np.sin(2 * np.pi * f * t * (1 - t)) + 0.026 * noise * np.exp(
                -90 * t
            )
    with wave.open(str(dest), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", ""))
        out.writeframes((np.clip(track, -1, 1) * 32767).astype("<i2").tobytes())


def render_segment(path, scene, cues, groups, opts, update):
    w = opts["width"]
    h = w * 16 // 9
    first, last = (round(scene["start"] * FPS), round(scene["end"] * FPS))
    cmd = [
        os.getenv("FFMPEG", "ffmpeg"),
        "-nostdin",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-threads",
        "3",
        "-bf",
        "0",
        "-video_track_timescale",
        "30000",
        "-movflags",
        "+faststart",
        str(path),
    ]
    frames = mini.frames(scene,w,cues,first,last-first,FPS,opts["intensity"]) if opts["character"] == mini.NAME else None
    prev = None
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for i in range(first, last):
                if frames is not None:
                    img = next(frames)
                    subtitles.draw(img, groups, i / FPS, opts["captions"])
                    proc.stdin.write(img.tobytes())
                    if i % 15 == 0:
                        update((i-first)/max(last-first,1))
                    continue
                # Animate on twos. Hold drawings, retain 30 Hz caption and mouth timing.
                t = i / FPS
                j = bisect_right(cues, t, key=itemgetter("start")) - 1
                mouth = cues[j]["value"] if j >= 0 and t < cues[j]["end"] else "X"
                if i == first or (i - first) % 2 == 0 or prev != mouth:
                    pose = animation.frame(
                        scene, max(scene["start"], t), mouth, w, opts["character"], opts["intensity"]
                    )
                    prev = mouth
                img = pose.copy()
                if (
                    scene["start"] > 0
                    and opts["character"] not in animation.graphite.CARRY
                    and i - first < 4
                    and opts["intensity"] > 0.1
                    and scene["variant"] % 3 == 0
                ):
                    # A four-frame ink wipe on cuts, with no words hidden.
                    edge = round(0.57 * w * (1 - (i - first + 1) / 4) ** 2)
                    img.paste("#fff1d8", (0, 0, edge, h))
                subtitles.draw(img, groups, t, opts["captions"])
                proc.stdin.write(img.tobytes())
                if i % 15 == 0:
                    update((i - first) / max(last - first, 1))
        finally:
            if frames is not None:
                frames.close()
            proc.stdin.close()
        if proc.wait(timeout=90):
            raise RuntimeError("FFmpeg failed to encode a scene.")


def mux(paths, wav, scenes, seconds, opts, dest):
    ff = os.getenv("FFMPEG", "ffmpeg")
    index = dest / "segments.txt"
    index.write_text("".join("file '" + p.name + "'\n" for p in paths), encoding="utf8")
    args = [
        ff,
        "-y",
        "-v",
        "error",
        "-nostdin",
        "-f",
        "concat",
        "-safe",
        "1",
        "-i",
        str(index),
        "-i",
        str(wav),
    ]
    sources = ["[1:a]aresample=48000[a1]"]
    if opts["sfx"]:
        effects(scenes, seconds, dest / "foley.wav")
        args += ["-i", str(dest / "foley.wav")]
        sources.append("[2:a]aresample=48000[a2]")
    if opts["music"] != "off":
        music = animation.ROOT / "local/music" / Path(opts["music"]).name
        args += ["-stream_loop", "-1", "-protocol_whitelist", "file,pipe", "-i", str(music)]
        n = len(sources) + 1
        sources.append(
            f"[{n}:a]aresample=48000,volume=0.07,afade=t=out:st={max(0, seconds - 1)}:d=1[a{n}]"
        )
    inputs = "".join(f"[a{i + 1}]" for i in range(len(sources)))
    filters = (
        ";".join(sources)
        + f";{inputs}amix=inputs={len(sources)}:duration=first:normalize=0,alimiter=limit=0.95:level=0:latency=1[a]"
    )
    args += [
        "-filter_complex",
        filters,
        "-map",
        "0:v:0",
        "-map",
        "[a]",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-ar",
        "48000",
        "-movflags",
        "+faststart",
        str(dest / "pending.mp4"),
    ]
    result = subprocess.run(args, capture_output=True, timeout=600)
    if result.returncode:
        raise RuntimeError(result.stderr.decode(errors="replace")[-500:])
    subprocess.run(
        [
            ff,
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-i",
            str(dest / "pending.mp4"),
            "-map",
            "0:v",
            "-map",
            "0:a",
            "-f",
            "null",
            "-",
        ],
        check=True,
        timeout=600,
    )
    (dest / "pending.mp4").replace(dest / "video.mp4")
