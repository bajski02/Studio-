"""Build the transparent RUNE animation kit with python -m pipeline.animation.rune.pack destination.zip."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

import cv2
import numpy as np
from PIL import Image

from .ink_actor import InkActor, SOURCE
from .motion import MOVES, EMOTIONS, ease
from .speech import SpeechTrack
from .stretch import MOUTHS, build

POSES = ("present", "shrug", "think", "idea")
MOODS = {
    "present": "grin",
    "idle": "warm",
    "explain": "pleased",
    "emphasize": "angry",
    "nod": "pleased",
    "shake head": "unimpressed",
    "double take": "shock",
    "lean in": "skeptical",
    "shrug": "confused",
    "look down": "sad",
    "look up": "curious",
    "laugh": "joy",
    "sigh": "disappointed",
    "show bag": "smug",
    "offer": "pleased",
    "question": "curious",
    "count in": "focused",
    "listen": "worried",
    "talk": "warm",
}
FPS = 30


def reaction(name):
    """Split the four illustration cels while retaining highlights inside the outline."""
    row, col = divmod(POSES.index(name), 2)
    with Image.open(SOURCE / "gestures.webp") as sheet:
        w, h = sheet.width // 2, sheet.height // 2
        rgb = np.array(sheet.crop((col * w, row * h, col * w + w, row * h + h)).convert("RGB"))
    dark = rgb.min(2)
    _, labels, stats, _ = cv2.connectedComponentsWithStats((dark < 215).astype("uint8"), 8)
    shape = (labels == 1 + stats[1:, 4].argmax()).astype("uint8")
    contours, _ = cv2.findContours(shape, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    inside = cv2.drawContours(shape.copy(), contours, -1, 1, -1)
    # Keep enclosed whites such as eyeballs and teeth. Remove open paper.
    border = cv2.dilate(inside, np.ones((3, 3), np.uint8))
    alpha = np.where(inside, 255, border * np.clip((251.0 - dark) * 5, 0, 255)).astype("uint8")
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0.48)
    return Image.fromarray(np.dstack((rgb, alpha)))


def speech_demo():
    # Silent test of closures, vowels, teeth and release. Use recorded cues for production.
    keys = [
        (4, 8, "A"),
        (8, 14, "D"),
        (14, 18, "H"),
        (18, 24, "E"),
        (24, 28, "B"),
        (28, 34, "C"),
        (34, 38, "G"),
        (38, 43, "F"),
        (43, 47, "A"),
    ]
    return SpeechTrack([dict(start=a / FPS, end=b / FPS, value=k) for a, b, k in keys])


def loop(move):
    cv2.setNumThreads(1)
    wide = move in ("present", "explain", "offer", "shrug", "show bag", "count in")
    actor = InkActor(480, 650) if wide else InkActor(400, 480)
    frames = []
    track = speech_demo() if move == "talk" else None
    for i in range(2 * FPS):
        t = i / FPS
        returning = t >= 1.54
        action = "explain" if track else move
        mood = MOODS[move]
        if returning:
            controls = dict(
                move="idle",
                emotion="warm",
                previous_move=action,
                previous_emotion=mood,
                previous_t=1.54,
            )
        else:
            controls = dict(move=action, emotion=mood, previous_emotion="warm")
        # Ease out of the hold and park secondary motion at the seam.
        frames.append(
            actor.render(
                t - 1.54 if returning else t,
                **controls,
                clock=t + 0.36,
                intensity=ease(t / 0.14) * ease((2 - t) / 0.26),
                framing="medium" if wide else "face",
                speech=track.at(t) if track else None,
            )
        )
    out = BytesIO()
    frames[0].save(
        out,
        "WEBP",
        save_all=True,
        append_images=frames[1:],
        loop=0,
        quality=91,
        duration=[round((i + 1) * 1000 / FPS) - round(i * 1000 / FPS) for i in range(len(frames))],
        method=2,
    )
    return move, out.getvalue()


def kit(path):
    cv2.setNumThreads(1)
    with TemporaryDirectory() as tmp, ZipFile(
        path, "w", compression=ZIP_DEFLATED, compresslevel=2
    ) as z:

        def still(key, im):
            f = BytesIO()
            im.save(f, "PNG", compress_level=3)
            z.writestr(key + ".png", f.getvalue())

        with ProcessPoolExecutor(max_workers=4) as pool:
            results = pool.map(loop, (*MOVES, "talk"))
            build(Path(tmp) / "RUNE.stretch")
            z.write(Path(tmp) / "RUNE.stretch", "RUNE.stretch")
            z.write(SOURCE / "Balance.svg", "Balance.svg")
            actor = InkActor(880, 1596)
            still("Stevan", actor.render(0.32, "idle", "warm", framing="full"))
            for pose in POSES:
                still("Poses/" + pose, reaction(pose))
            actor = InkActor(636, 824)
            for mood in EMOTIONS:
                still("Expressions/" + mood, actor.render(0.32, "idle", mood))
            actor = InkActor(416, 475)
            for code, label in {**MOUTHS, "X": "Rest"}.items():
                mouth = SpeechTrack([dict(start=0, end=1, value=code)]).at(0.5)
                still(
                    "Speech/" + code + " - " + label,
                    actor.render(0.32, "idle", "warm", speech=mouth, framing="face"),
                )
            for name, data in results:
                print(name, len(data), flush=True)
                z.writestr("Motion/" + name + ".webp", data)
        z.writestr("Open.html", catalog(z.namelist()))


def catalog(paths):
    html = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RUNE / Stevan</title>
<style>body{max-width:1180px;margin:auto;padding:4vw;background:#1a1917;color:#fff3e3;font:16px system-ui}h1{letter-spacing:.04em}h2{margin-top:2em}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(190px,42%),1fr));gap:18px}a{color:inherit;text-decoration-color:#df805a;text-underline-offset:.3em}section a{text-decoration:none;text-transform:capitalize}img{width:100%;display:block;object-fit:contain;object-position:center bottom;aspect-ratio:4/5;background:#f4eada;border-radius:6px;margin-bottom:8px}a:hover img{background:#fff8ed}p{line-height:1.55;color:#e5d6c7}</style>
<h1>RUNE / Stevan</h1><p><a href="Stevan.png">Standing pose</a> &nbsp; · &nbsp; <a href="RUNE.stretch" download>Stretchy Studio project</a> &nbsp; · &nbsp; <a href="Balance.svg">Balance symbol</a></p>
<p>Select a drawing to open its transparent file. Talk is a silent mouth exercise. Use the Studio rig with your own recording for timed dialogue.</p>"""
    for group, title in [
        ("Motion", "Motion loops"),
        ("Poses", "Gesture drawings"),
        ("Expressions", "Expressions"),
        ("Speech", "Speech shapes"),
    ]:
        html += "<h2>" + title + "</h2><section>"
        for path in paths:
            if path.startswith(group + "/"):
                html += f'<a href="{path}"><img loading="lazy" src="{path}" alt="">{Path(path).stem}</a>'
        html += "</section>"
    return html + "</html>"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    kit(parser.parse_args().output)
