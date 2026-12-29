"""Optional streaming bridge. Keep one Node process per scene, never one per frame."""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from functools import lru_cache
from PIL import Image

ROOT = Path(__file__).resolve().parents[2] / "performer"
NAME = "Stevan Mini"
MOODS = {
    "wry": "smug",
    "frustrated": "angry",
    "warm": "pleased",
    "joy": "grin",
    "shock": "surprised",
    "sad": "sad",
}
ACTIONS = {
    "sit": "think",
    "call": "phone call",
    "bill": "check phone",
    "wallet": "show bag",
    "balance": "shrug",
    "luggage": "walk",
    "frustration": "facepalm",
    "skeptical": "lean",
    "coffee": "nod",
    "basketball": "jump",
}


@lru_cache(maxsize=1)
def moves():
    if (
        not shutil.which("node")
        or not (ROOT / "node_modules" / "@napi-rs" / "canvas").exists()
    ):
        return []
    try:
        return json.loads(
            subprocess.check_output(
                [
                    "node",
                    "-e",
                    "console.log(JSON.stringify(require('./render.cjs').rig.moves))",
                ],
                cwd=ROOT,
                timeout=8,
            )
        )
    except (OSError, ValueError, subprocess.SubprocessError):
        return []


def frames(scene, width, cues, first, count, fps, intensity):
    from . import background, PLACES

    height = width * 16 // 9
    action = scene["action"]
    move = ACTIONS.get(action, action)
    if move not in moves():
        move = "talk"
    mood = scene.get("mood", "neutral")
    emotion = scene.get(
        "emotion",
        {"skeptical": "skeptical", "laugh": "laughing", "frustration": "angry"}.get(
            action, MOODS.get(mood, "neutral")
        ),
    )
    frame = scene.get(
        "framing",
        (
            "bust"
            if move
            in (
                "talk",
                "idle",
                "listen",
                "think",
                "laugh",
                "nod",
                "shake head",
                "double take",
                "check phone",
            )
            else "full"
        ),
    )
    opts = dict(
        width=width,
        height=height,
        fps=fps,
        seconds=count / fps,
        offset=first / fps,
        move=move,
        emotion=emotion,
        cues=cues,
        frame=frame,
        carry=scene.get("carry", "crossbody"),
        drawIn=scene.get("entrance", True),
        lockHead=scene.get("lockHead", False),
        intensity=intensity,
    )
    place = scene["place"]
    if place in PLACES:
        plate = Image.new("RGB", (width, height), "#f4e6cb")
    else:
        plate = background(place, width).crop((18, 18, width + 18, height + 18))
    with tempfile.TemporaryDirectory() as d:
        file = Path(d) / "shot.json"
        file.write_text(json.dumps(opts), encoding="utf-8")
        with subprocess.Popen(
            ["node", ROOT / "render.cjs", file], stdout=subprocess.PIPE
        ) as proc:
            try:
                for i in range(count):
                    data = proc.stdout.read(width * height * 4)
                    if len(data) != width * height * 4:
                        raise RuntimeError("Incomplete Stevan Mini frame")
                    layer = Image.frombytes("RGBA", (width, height), data)
                    frame = plate.copy()
                    frame.paste(layer, (0, 0), layer)
                    yield frame
                if proc.wait(timeout=15):
                    raise RuntimeError("Mini renderer failed")
            finally:
                if proc.poll() is None:
                    proc.terminate()


def preview(place, action):
    return next(
        frames(
            dict(action=action, place=place, entrance=False, mood="warm"),
            540,
            [],
            0,
            1,
            30,
            1,
        )
    )
