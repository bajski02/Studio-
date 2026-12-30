"""Shot direction for the clean-line recut on Stevan's original recording clock."""

from pathlib import Path
from functools import lru_cache
from math import sin
import json, subprocess
import numpy as np
from PIL import Image
from .animation.rune.rhubarb import RhubarbTrack, correct, recognize
from .shorts import amp, words, job, ease

frames = job / "cels"
source = recognize(job, amp, words)
pickups = Path(__file__).resolve().parents[1] / "episodes/dryer/contacts.json"
cues = correct(source, json.loads(pickups.read_text()))
speech = RhubarbTrack(cues, amp / 32768.0)


def acting(t):
    def pulse(a, b, c, d):
        return ease((t - a) / (b - a)) * (1 - ease((t - c) / (d - c)))

    gazeX = gazeY = 0
    smile = 0
    nod = 0.09 * sin(t * 4.32)
    if t < 6.37:
        key = "listening"
        u = t - 3.63
        nod -= 0.36 * pulse(4.12, 4.28, 4.33, 4.66)
        smile = 0.44 * pulse(3.8, 4.9, 5.46, 6.15)
    elif 15 <= t < 17.25:
        key = "surprised"
        u = t - 15.42
        gazeY = -2 * pulse(15.19, 15.48, 16.82, 17.18)
    elif 19.36 <= t < 21.04:
        key = "amused"
        u = t - 19.25
        smile = 0.91 * pulse(19.52, 20.05, 20.71, 21.06)
        nod -= 0.55 * pulse(19.82, 20.0, 20.04, 20.33)
    elif 24.74 <= t < 26.36:
        key = "skeptical"
        u = t - 24.52
    elif 30.3 <= t < 34.35:
        key = "surprised"
        u = (t - 31.93) * 1.05
        gazeY = 5 * pulse(30.32, 30.64, 33.31, 33.81)
        gazeX = 2 * pulse(30.32, 30.64, 33.31, 33.81)
        nod -= 0.82 * pulse(30.36, 30.98, 32.38, 32.78)
    elif 34.35 <= t < 37.49:
        key = "annoyed"
        u = t - 34.24
        nod += 0.45 * pulse(34.38, 34.65, 35.07, 35.51) - 0.35 * pulse(
            36.82, 37.0, 37.05, 37.33
        )
    elif t >= 44.15:
        key = "skeptical"
        u = t - 45.11
        smile = 0.39 * pulse(46.74, 47.14, 47.66, 48.16)
    else:
        return
    v = speech.at(t)
    return dict(
        name=key,
        time=max(0, min(3.2, u)),
        v=v,
        nod=nod,
        gazeX=gazeX,
        gazeY=gazeY,
        smile=smile,
        id=round(1000 * t),
    )


def prepare(times):
    frames.mkdir(exist_ok=True)
    rows = {row["id"]: row for t in [*times, 6.365, 26.355] if (row := acting(t))}
    (frames / "takes.json").write_text(json.dumps(list(rows.values())))
    subprocess.run(
        ["node", "pipeline/animation/rune/studies/dialogue.cjs", str(frames)], check=True
    )


@lru_cache(1)
def body():
    return Image.open(frames / "body.png").convert("RGBA")


def portrait(im, act, u, t, scale, x=335, entrance=True):
    # Match the existing lens moves. Work at double size around the face.
    s = scale * 0.52
    if act == "double take":
        s = 1.99 + 0.38 * (scale - 4.07)
    if t < 6.37:
        entrance = False
        s = 1.57 + 0.46 * (scale - 3.18)
    if 30.3 <= t < 34.35:
        s = 1.07
    dx = x - 318 * s + 3.4 * sin(t * 2.87)
    dy = 126 - 36 * (s - 1.55) - 3.1 * sin(2.4 * t)
    if t > 34.35 and t < 37.49:
        dy = 63
    if 30.3 <= t < 34.35:
        dy = 198
    if entrance:
        enter = 1 - ease(u / 0.218)
        dy += 25 * enter
        dx -= 13 * enter
    with Image.open(frames / (str(round(1000 * t)) + ".png")) as src:
        head = src.convert("RGBA")

    # Subpixel positioning, with the torso and the jaw sharing the same origin.
    def project(art, left, top, k):
        return (
            art.convert("RGBa")
            .transform(
                im.size,
                Image.Transform.AFFINE,
                (k / s, 0, -(dx / s + left) * k, 0, k / s, -(dy / s + top) * k),
                Image.Resampling.BICUBIC,
            )
            .convert("RGBA")
        )

    a = project(body(), 0, 0, 1)
    a.alpha_composite(project(head, 140, -30, 2))
    if entrance and u < 0.185:
        y, x0 = np.ogrid[:1280, :720]
        edge = 1430 * ease((u + 0.036) / 0.22)
        mask = np.clip(
            (edge - y + 24 * np.sin(x0 * 0.019 + y * 0.009) + 8 * np.sin(y * 0.38 + x0 * 0.021))
            / 32,
            0,
            1,
        )
        a.putalpha(Image.fromarray((mask * np.asarray(a.getchannel("A"))).astype("uint8")))
    im.paste(a, mask=a)
