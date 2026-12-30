"""Build an editable cel library for Stretchy Studio's .stretch v0.1 format.

Run python -m pipeline.animation.rune.stretch RUNE.stretch
The editor owns the cel order and timing. The Studio rig remains the source
of the drawings. No external textures, audio files or network access needed.
"""

import argparse
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from PIL import ImageChops

from .speech import SpeechTrack

SIZE = (512, 768)
FPS = 30
EXPRESSIONS = (
    "warm",
    "sad",
    "angry",
    "joy",
    "skeptical",
    "surprised",
    "embarrassed",
    "wink",
    "confused",
    "worried",
    "smug",
    "deadpan",
)
MOUTHS = {
    "A": "Closed",
    "B": "Consonants",
    "C": "Wide",
    "D": "Open",
    "E": "Rounded",
    "F": "Pursed",
    "G": "F or V",
    "H": "Tongue raised",
}


def _clip(ident, name, sequence, duration, layers):
    # Track all cels, including inactive ones, to give each clip a clean start.
    # Milliseconds are the editor's native unit. Stepped keys prevent ghosts.
    tracks = []
    for layer in layers:
        keys = []
        for frame, active in sequence:
            value = int(layer == active)
            if not keys or keys[-1]["value"] != value:
                keys.append(
                    dict(time=(frame * 1000000 // FPS) / 1000, value=value, easing="stepped")
                )
        tracks.append(dict(nodeId=layer, property="opacity", keyframes=keys))
    return dict(
        id=ident,
        name=name,
        fps=FPS,
        duration=round(duration * 1000 / FPS),
        tracks=tracks,
        audioTracks=[],
    )


def _library(actor):
    # The same head pin, eye line and breathing phase keep every swap registered.
    def draw(mood="warm", speech=None):
        return actor.render(0.32, "idle", mood, speech=speech, framing="full")

    cels = {mood: (mood.title(), draw(mood)) for mood in EXPRESSIONS}
    for code, label in MOUTHS.items():
        track = SpeechTrack([dict(start=0, end=1, value=code)])
        cels[code] = (f"{code} - {label}", draw(speech=track.at(0.5)))

    # A silent articulation exercise. Sample the same eased controls used for
    # narration on alternate frames, including the approach and final release.
    cues = [
        dict(start=a / FPS, end=b / FPS, value=code)
        for a, b, code in [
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
    ]
    speech = SpeechTrack(cues)
    talk = [(0, "warm")]
    for frame in range(4, 49, 2):
        key = f"talk{frame:02d}"
        cels[key] = (f"Talk {frame:02d}", draw(speech=speech.at(frame / FPS)))
        talk.append((frame, key))
    talk.append((50, "warm"))
    clips = [
        _clip(
            "acting",
            "Expressions",
            [(24 * i, e) for i, e in enumerate(EXPRESSIONS)],
            len(EXPRESSIONS) * 24,
            cels,
        ),
        _clip("talk", "Talking", talk, 54, cels),
        _clip(
            "mouths",
            "Mouth shapes",
            [(15 * i, c) for i, c in enumerate(MOUTHS)],
            len(MOUTHS) * 15,
            cels,
        ),
    ]
    return cels, clips


def _layers(cels):
    # Reuse every common row below the chin. The art switches in one piece,
    # so no neck cut or floating lip is exposed during expression changes.
    base = cels["warm"][1]
    changes = [ImageChops.difference(base, im).getbbox(alpha_only=False) for _, im in cels.values()]
    cut = min(base.height, 8 + max((r[3] for r in changes if r), default=0))
    if cut < base.height:
        yield "body", "Body and RUNE", cut, base.crop((0, cut, base.width, base.height))
    for key, (name, im) in cels.items():
        yield key, name, 0, im.crop((0, 0, base.width, cut))


def _write(path, actor):
    cels, clips = _library(actor)
    canvas = dict(width=SIZE[0], height=SIZE[1], x=0, y=0, bgEnabled=False, bgColor="#fff3df")
    project = dict(
        version="0.1",
        canvas=canvas,
        textures=[],
        nodes=[],
        animations=clips,
        parameters=[],
        physics_groups=[],
    )
    with ZipFile(path, "w") as out:
        for order, (key, name, y, tile) in enumerate(_layers(cels)):
            buffer = BytesIO()
            tile.save(buffer, "PNG")
            src = f"textures/{key}.png"
            out.writestr(ZipInfo(src), buffer.getvalue())
            project["textures"].append(dict(id=key, source=src))
            x0, y0, x1, y1 = tile.getbbox()
            transform = dict(
                x=0, y=y, rotation=0, scaleX=1, scaleY=1, pivotX=(x0 + x1) / 2, pivotY=(y0 + y1) / 2
            )
            project["nodes"].append(
                dict(
                    id=key,
                    type="part",
                    name=name,
                    parent=None,
                    draw_order=order,
                    opacity=int(key in ("body", "warm")),
                    visible=True,
                    clip_mask=None,
                    transform=transform,
                    meshOpts=None,
                    mesh=None,
                    imageWidth=tile.width,
                    imageHeight=tile.height,
                    imageBounds=dict(minX=x0, minY=y0, maxX=x1, maxY=y1),
                    blendShapes=[],
                    blendShapeValues={},
                )
            )
        out.writestr(ZipInfo("project.json"), json.dumps(project), compress_type=ZIP_DEFLATED)


def build(path):
    from .ink_actor import InkActor

    _write(Path(path), InkActor(*SIZE))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
