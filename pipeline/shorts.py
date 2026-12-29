"""Photo + graphite episode compositor. Run with python -m pipeline.shorts JOB_DIRECTORY."""

import json, sys, subprocess
from pathlib import Path
from math import sin, cos, pi, exp
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
from pipeline.animation.graphite import actor
from pipeline import subtitles

job = Path(sys.argv[1])
W, H, F = 720, 1280, 24
shots = json.loads((job / "shots.json").read_text())
words = json.loads((job / "words.json").read_text())
groups = subtitles.group(words)
amp = np.frombuffer(
    subprocess.check_output(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-i",
            str(job / "voice.wav"),
            "-ar",
            "16000",
            "-ac",
            "1",
            "-f",
            "s16le",
            "-",
        ]
    ),
    dtype="<i2",
).astype(float)


def ease(v):
    v = max(0, min(1, v))
    return v * v * (3 - 2 * v)


@lru_cache(6)
def photo(name):
    im = ImageOps.exif_transpose(Image.open(job / "photos" / (name + ".jpg"))).convert(
        "RGB"
    )
    if name == "laundromat6":
        s = im.width / 480
        im = im.crop(tuple(round(s * i) for i in (68, 0, 222, 274)))
    return ImageOps.fit(im, (864, 1536), Image.Resampling.LANCZOS)


@lru_cache(12)
def garment(k):
    im = Image.new("RGBA", (300, 300))
    d = ImageDraw.Draw(im)
    ink = "#29252a"

    def stroke(p, w=4, c=ink):
        d.line(p, fill=c, width=w, joint="curve")

    if k == 0:
        p = [
            (103, 42),
            (130, 55),
            (170, 55),
            (197, 42),
            (241, 54),
            (294, 114),
            (246, 153),
            (218, 126),
            (225, 265),
            (75, 265),
            (82, 126),
            (54, 153),
            (6, 114),
            (59, 54),
            (103, 42),
        ]
        d.polygon(p, "#af5045")
        d.arc((104, 20, 196, 86), 0, 180, fill=ink, width=5)
        stroke([(78, 251), (221, 251)], 3)
        stroke([(89, 175), (84, 226), (100, 205)], 2)
        stroke([(177, 108), (177, 81), (192, 91), (177, 98), (194, 111)], 4, "#efd3a1")
    elif k == 1:
        p = [
            (93, 16),
            (207, 16),
            (240, 279),
            (176, 285),
            (148, 114),
            (120, 285),
            (57, 276),
            (93, 16),
        ]
        d.polygon(p, "#577693")
        stroke([(90, 39), (208, 39)])
        stroke([(149, 39), (149, 86)])
        stroke([(93, 53), (119, 45)])
        stroke([(182, 45), (207, 53)])
    else:
        p = [(41, 80), (252, 80), (272, 218), (30, 218), (41, 80)]
        d.polygon(p, "#eadbb9")
        for y in (98, 107, 191, 200):
            stroke([(43, y), (254, y)], 5, "#99683d")
    stroke(p, 6)
    return im


def paste(im, art, x, y, size, angle=0):
    if size < 2:
        return
    a = art.resize(
        (round(size), round(size * art.height / art.width)), Image.Resampling.BILINEAR
    )
    if angle:
        a = a.rotate(angle, Image.Resampling.BICUBIC, expand=True)
    im.paste(a, (round(x - a.width / 2), round(y - a.height / 2)), a)


def scene(i, t):
    start, name, act, x, size, fx = shots[i]
    u = t - start
    p = ease(u / (shots[i + 1][0] - start))
    z = 1 + 0.105 * p
    a, b = 720 / z, 1280 / z
    left = (864 - a) * (
        0.5 if fx == "spin" else (0.15 + 0.7 * p if i % 2 else 0.85 - 0.7 * p)
    )
    top = (1536 - b) * (0.04 if fx == "spin" else 0.45)
    im = photo(name).resize(
        (W, H), Image.Resampling.BILINEAR, box=(left, top, left + a, top + b)
    )
    if act:
        n = round(t * 16000)
        rms = np.mean(np.abs(amp[n - 300 : n + 600]))
        mouth = "XBGCD"[sum(rms > q for q in (260, 900, 1700, 3300))]
        show = i == 0 or not shots[i - 1][2]
        art = actor("crossbody", act, u, mouth, 1, show)
        w = round(size * (1 + 0.055 * p))
        h = round(w * 1024 / 420)
        art = art.resize((w, h), Image.Resampling.BILINEAR)
        xy = (round(x - w / 2), round(140 - 0.05 * h))
        im.paste(art, xy, art)
    if fx == "spin":
        for k, cue in enumerate(config["throw"]):
            if t < cue:
                continue
            ang = (t - cue) * 4.5 + 2 * k
            r = 84 + 220 * (1 - ease((t - cue) / 0.34))
            paste(
                im,
                garment(k),
                360 + r * cos(ang),
                490 + 42 * p + r * sin(ang),
                146 + 140 * (1 - ease((t - cue) / 0.35)),
                ang * -57,
            )
    if fx in ("shrink", "tiny", "reveal"):
        v = ease((u - 0.78 if i == 1 else u - 0.24) / 0.75) if fx == "shrink" else 1
        if fx == "reveal":
            v = 1 - ease(u / 0.38)
        paste(
            im,
            garment(0),
            535,
            535 + 10 * sin(u * 4),
            355 - 190 * v,
            -10 + 9 * sin(3 * u),
        )
    if fx == "clock":
        d = ImageDraw.Draw(im)
        d.ellipse((196, 352, 524, 680), fill="#f9ecd4", outline="#29252a", width=9)
        for j in range(12):
            q = j * pi / 6
            d.line(
                (
                    360 + 132 * sin(q),
                    516 - 132 * cos(q),
                    360 + 150 * sin(q),
                    516 - 150 * cos(q),
                ),
                fill="#29252a",
                width=6,
            )
        for r, q in [(120, 2 * pi * p), (83, pi / 2 + pi * p / 6)]:
            d.line(
                (360, 516, 360 + r * sin(q), 516 - r * cos(q)), fill="#a34137", width=10
            )
    return im


config = json.loads((job / "edit.json").read_text())
ranges = list(
    zip(
        [shots[0][0]] + [b for a, b in config["cuts"]],
        [a for a, b in config["cuts"]] + [shots[-1][0]],
    )
)
clock = [a + i / F for a, b in ranges for i in range(round((b - a) * F))]


def render(t):
    i = max(k for k, row in enumerate(shots[:-1]) if row[0] <= t)
    frame = scene(i, t)
    u = t - shots[i][0]
    if i and u < 0.2:
        frame = Image.blend(scene(i - 1, t), frame, ease(u / 0.2))
    subtitles.draw(frame, groups, t)
    return frame


def mix():
    import wave

    rate = 48000
    a = np.frombuffer(
        subprocess.check_output(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-i",
                str(job / "voice.wav"),
                "-ar",
                str(rate),
                "-ac",
                "1",
                "-f",
                "f32le",
                "-",
            ]
        ),
        dtype="<f4",
    ).copy()
    rng = np.random.default_rng(721)
    for i, (time, _, act, *_) in enumerate(shots):
        if act and (not i or not shots[i - 1][2]):
            t = np.arange(int(0.49 * rate)) / rate
            s = rng.normal(size=len(t))
            s = np.convolve(s, np.ones(10) / 10, "same")
            noise = (
                np.diff(s, prepend=0)
                * np.sin(np.pi * t / 0.49) ** 2
                * (0.55 + 0.45 * np.sin(87 * t))
            )
            off = round(time * rate)
            a[off : off + len(t)] += 0.065 * noise
    for j, time in enumerate(config["throw"]):
        t = np.arange(int(0.22 * rate)) / rate
        off = round(time * rate)
        a[off : off + len(t)] += (
            0.058 * np.sin(2 * pi * (165 + 26 * j - 210 * t) * t) * np.exp(-25 * t)
        )
    t = np.arange(int(0.64 * rate)) / rate
    off = round(27.44 * rate)
    a[off : off + len(t)] += 0.021 * np.sin(2 * pi * 1360 * t) * np.exp(-7 * t)
    with wave.open(str(job / "mix.wav"), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", ""))
        out.writeframes((np.clip(a, -0.94, 0.94) * 32767).astype("<i2").tobytes())


if __name__ != '__main__':
    pass
elif len(sys.argv) > 2:
    sheet = Image.new("RGB", (900, 1280))
    for i, row in enumerate(shots[:-1]):
        t = min(row[0] + 0.9, shots[i + 1][0] - 0.15)
        sheet.paste(render(t).resize((180, 320)), (180 * (i % 5), 320 * (i // 5)))
    sheet.save(job / "review.jpg", quality=90)
else:
    filters = ";".join(
        f"[1:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={b-a-.014}:d=0.014[a{i}]"
        for i, (a, b) in enumerate(ranges)
    )
    filters += (
        ";"
        + "".join(f"[a{i}]" for i in range(len(ranges)))
        + f"concat=n={len(ranges)}:v=0:a=1[out]"
    )
    mix()
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "720x1280",
        "-r",
        str(F),
        "-i",
        "-",
        "-i",
        str(job / "mix.wav"),
        "-filter_complex",
        filters,
        "-map",
        "0:v",
        "-map",
        "[out]",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        str(job / "preview.mp4"),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for t in clock:
            proc.stdin.write(render(t).tobytes())
    if proc.returncode:
        raise RuntimeError("Encoding failed")
