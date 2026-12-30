"""RUNE portrait edit. python -m pipeline.rune_dryer JOB [review]"""

from .shorts import job, words, amp, photo, scene, ranges, ease, garment, paste
from .animation.graphite import actor
from .animation.speech import track
from .rune_mix import mix
from math import sin, pi
from functools import lru_cache
from pathlib import Path
from bisect import bisect_right
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import sys, subprocess
import numpy as np

FPS = 30
clock = [a + i / FPS for a, b in ranges for i in range(round((b - a) * FPS))]
speech = track(amp, words)
cream = "#fff2d7"
gold = "#ecbf6b"
ink = "#181b19"
fontpath = (
    Path(__file__).resolve().parents[1]
    / "assets/fonts/BarlowCondensed_700Bold_Italic.ttf"
)


@lru_cache(100)
def font(s):
    return ImageFont.truetype(str(fontpath), s)


def label(im, y, text, size=90, color=cream, bg=None, limit=615):
    d = ImageDraw.Draw(im)
    size = min(size, int(size * limit / d.textlength(text, font=font(size))))
    f = font(size)
    w = d.textlength(text, font=f)
    if bg:
        d.rounded_rectangle(
            (340 - w / 2, y - size * 0.57, 380 + w / 2, y + size * 0.57),
            radius=9,
            fill=bg,
        )
    d.text(
        (360, y - size * 0.028),
        text,
        font=f,
        anchor="mm",
        fill=color,
        stroke_width=0 if bg else 3,
        stroke_fill=ink,
    )


cuts = [
    0,
    3,
    6,
    8,
    9,
    12,
    13,
    17,
    20,
    23,
    26,
    29,
    31,
    34,
    35,
    39,
    42,
    46,
    47,
    49,
    52,
    53,
    54,
    55,
    58,
    61,
    65,
    69,
    71,
    74,
    76,
    78,
    81,
    82,
    85,
    88,
    91,
    94,
    96,
    100,
    104,
    108,
    110,
    113,
    117,
    118,
]
anchors = [words[k]["start"] for k in cuts[:-1]]


def caption(im, t):
    i = max(0, bisect_right(anchors, t) - 1)
    k = cuts[i]
    line = words[k : cuts[i + 1]]
    if t > line[-1]["end"] + 0.29:
        return
    phrase = " ".join(w["text"] for w in line).upper().strip(".,")
    key = k in [3, 8, 9, 13, 34, 39, 46, 52, 53, 54, 58, 74, 81, 85, 88, 110, 117]
    bump = 1 - ease((t - anchors[i]) / 0.115)
    label(
        im,
        842 + int(13 * bump),
        phrase,
        round((92 if key else 78) * (1 - 0.08 * bump)),
        ink if key else cream,
        gold if key else "#191b1c",
    )


@lru_cache(12)
def plate(name, blur):
    a = ImageEnhance.Color(photo(name)).enhance(0.72)
    if blur:
        a = a.filter(ImageFilter.GaussianBlur(6))
    return Image.blend(a, Image.new("RGB", a.size, "#171911"), 0.4 if blur else 0.14)


def backdrop(name, p, blur):
    w = 804 - 65 * p
    x = (864 - w) * (0.22 + 0.5 * p)
    return plate(name, blur).resize(
        (720, 1280), Image.Resampling.BILINEAR, box=(x, 35, x + w, 35 + w * 16 / 9)
    )


def portrait(im, act, u, t, scale, x=335, entrance=True):
    shape = speech[round(t * 100)]
    art = actor("crossbody", act, u * 1.02 + 0.045, shape, 0.76, entrance)
    top = round(135 - 47 * scale)
    art = art.crop((0, 0, 420, min(1024, round((1281 - top) / scale))))
    art = art.resize(
        (round(420 * scale), round(art.height * scale)), Image.Resampling.BICUBIC
    )
    im.paste(art, (round(x - scale * 230), top), art)


@lru_cache(1)
def paper():
    r = np.random.default_rng(811)
    a = np.clip(r.normal(0, 2.8, (1280, 720, 1)) + [29, 32, 29], 0, 255)
    return Image.fromarray(np.uint8(a))


def card(title, u):
    im = paper().copy()
    d = ImageDraw.Draw(im)
    d.line((80, 283, 640, 283), fill=gold, width=2)
    label(im, 216, title, 59, gold)
    return im


def picture(t):
    if t < 6.37:
        im = backdrop("american-flag-new-york9", ease((t - 3.63) / 3), 1)
        portrait(im, "explain", t - 3.63, t, 3.18 + 0.29 * ease((t - 4.83) / 0.4))
    elif t < 10.11:
        u = t - 6.37
        im = card("THE DAMAGE", u)
        size = 440 - 300 * ease((t - 7.25) / 0.66)
        paste(im, garment(0), 360, 512, size, 6 * sin(u * 5))
        if t >= 7.88:
            label(im, 675, "−50%", 125, gold)
    elif t < 15:
        im = backdrop(
            "belgrade2" if t < 12.55 else "drying-clothes13", ease((t - 10) / 5), 0
        )
    elif t < 17.25:
        im = backdrop("laundromat17", ease((t - 15) / 2), 1)
        portrait(im, "think", t - 15, t, 2.92 + 0.22 * ease((t - 15) / 2))
    elif t < 19.36:
        im = backdrop("dryer2", ease((t - 17.25) / 2), 0)
    elif t < 21.04:
        im = backdrop("laundromat10", ease((t - 19.36) / 2), 1)
        portrait(im, "nod", t - 19.36, t, 3.46 + 0.48 * ease((t - 19.88) / 0.15))
    elif t < 24.74:
        im = scene(7, t)
    elif t < 26.36:
        im = backdrop("dryer5", ease((t - 24.74) / 2), 1)
        portrait(im, "skeptical", t - 24.74, t, 3.66)
    elif t < 27.76:
        im = card("DRYER TIMER", t - 26.36)
        label(im, 520, "%02d:00" % round(60 * (1 - ease((t - 26.36) / 1.05))), 208)
    elif t < 30.3:
        im = backdrop(
            "laundromat17" if t < 29.2 else "folded-shirts11",
            ease((t - 27.76) / 2.6),
            0,
        )
    elif t < 34.35:
        im = backdrop("laundromat7", ease((t - 30.3) / 4), 1)
        portrait(im, "think", t - 30.3, t, 2.12, 180)
        paste(im, garment(0), 519, 536, 350 - 210 * ease((t - 32.4) / 0.6), 8)
    elif t < 37.49:
        im = backdrop("laundromat7", 0.9, 1)
        portrait(
            im,
            "double take",
            t - 34.35,
            t,
            4.07 + 0.35 * ease((t - 36.7) / 0.24),
            316,
            False,
        )
    elif t < 38.4:
        im = backdrop("laundromat3", 0.54, 0)
    elif t < 42.08:
        im = card("AFTER ONE CYCLE", t - 38.4)
        paste(im, garment(0), 218, 515, 256, 5)
        paste(im, garment(1), 484, 519, 270, -6)
        label(im, 703, "SAME GUY. NEW SIZE.", 63)
    elif t < 44.15:
        im = backdrop("virginia-tech3", ease((t - 42.08) / 2), 0)
    else:
        im = backdrop("laundromat10", ease((t - 44.15) / 4), 1)
        portrait(im, "skeptical", t - 44.15, t, 3.08 + 0.73 * ease((t - 45.86) / 0.28))
    return im


def finished(t):
    im = picture(t)
    for tick in (6.37, 10.11, 26.36, 27.76, 38.4, 42.08):
        if tick <= t < tick + 0.166:
            edge = round(720 * ease((t - tick + 0.024) / 0.19))
            old = picture(tick - 0.005)
            im.paste(old.crop((edge, 0, 720, 1280)), (edge, 0))
            ImageDraw.Draw(im).rectangle((edge - 5, 0, edge + 5, 1280), fill=gold)
            break
    caption(im, t)
    return im


if __name__ == "__main__":
    use_ink = "--ink" in sys.argv
    if use_ink:
        from .dryer_ink import prepare, portrait

        sys.argv.remove("--ink")
        prepare(
            clock
            if len(sys.argv) == 2
            else [4.36, 16, 20, 25.3, 30.95, 33, 34.75, 46.9]
        )
        mix(job, ranges, 0.037, 1.19)
    else:
        mix(job, ranges)
    if len(sys.argv) > 2:
        sheet = Image.new("RGB", (800, 1140))
        for i, t in enumerate(
            [
                4.36,
                7.96,
                11.73,
                13,
                16,
                19,
                20,
                23.97,
                25.3,
                27.21,
                30.95,
                33,
                34.75,
                39,
                43.38,
                46.9,
            ]
        ):
            sheet.paste(finished(t).resize((160, 284)), (160 * (i % 5), 284 * (i // 5)))
        sheet.save(job / "proof.jpg", quality=92)
    else:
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
            "30",
            "-i",
            "-",
            "-i",
            str(job / "mix2.wav"),
            *(
                [
                    "-af",
                    "volume=2dB,aresample=192000,alimiter=limit=0.81:attack=5:release=60:level=false:latency=true,aresample=48000",
                ]
                if use_ink
                else []
            ),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
            "-threads",
            "4",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(job / "rune.mp4"),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            for t in clock:
                proc.stdin.write(finished(t).tobytes())
        if proc.returncode:
            raise RuntimeError("Render failed")
