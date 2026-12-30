"""Ink rig. Coordinates are in a 540 x 960 design space. All motion is time based."""

import json
from functools import lru_cache
from math import cos, exp, sin
from pathlib import Path

from . import graphite, rune
from .rune.speech import SpeechTrack

try:
    import aggdraw as ag
except ImportError:
    ag = None  # Optional for graphite-only rendering.
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"


def data(name):
    return json.loads((ASSETS / name).read_text(encoding="utf8"))


PALETTES = data("characters/palette.json")
PALETTES["Waist"] = PALETTES["Stevan"]
PALETTES["RUNE"] = PALETTES["Stevan"]
FRAMINGS = ("bust", "medium", "full", "face")
ACTIONS = data("animations/actions.json")
ACTIONS += [a for a in graphite.ACTIONS if a not in ACTIONS]
MOUTHS = data("mouth_shapes/visemes.json")
BROWS = data("expressions/brows.json")
PLACES = ["cafe", "bedroom", "classroom", "airport", "office", "street", "mountains", "car", "japan"]
INK, SKIN, SHADE, PAPER = "#211e20", "#ffbf8d", "#e98861", "#fff2d7"


@lru_cache(maxsize=4)
def background(place, width):
    if place in PLACES:
        i = PLACES.index(place)
        with Image.open(ASSETS / "backgrounds/atlas.webp") as atlas:
            x, y = (i % 3) * 341, (i // 3) * 512
            im = atlas.crop((x + 5, y + 5, x + 336, y + 507))
    else:
        with Image.open(ROOT / "local/backgrounds" / (place + ".png")) as source:
            im = source.convert("RGB")
    size = (width + 36, width * 16 // 9 + 36)
    im = ImageOps.fit(im.convert("RGB"), size).filter(ImageFilter.GaussianBlur(width / 430))
    return Image.blend(im, Image.new("RGB", size, "#ffefce"), 0.16)


@lru_cache(maxsize=480)
def symbol(s):
    import aggdraw as ag
    return ag.Symbol(s)


class Ink:
    def __init__(self, image, x, y, scale):
        self.d = ag.Draw(image)
        self.x, self.y, self.k = x, y, scale
        self.origin()

    def origin(self, x=0, y=0, angle=0):
        a, b = self.k * cos(angle), self.k * sin(angle)
        self.d.settransform((a, -b, self.x + self.k * x, b, a, self.y + self.k * y))

    def p(self, s, fill=None, w=3, c=INK):
        pen = ag.Pen(c, w) if w else None
        self.d.symbol((0, 0), symbol(s), pen, ag.Brush(fill) if fill else None)

    def e(self, x, y, rx, ry, fill, c=INK, w=0):
        self.d.ellipse((x - rx, y - ry, x + rx, y + ry), ag.Pen(c, w) if w else None, ag.Brush(fill))

    def line(self, points, w=3, c=INK):
        self.d.line(points, ag.Pen(c, w))

    def label(self, x, y, txt, size, c=INK):
        # Text is rendered separately after the transform is reset.
        self.d.flush()
        font = ImageFont.truetype(str(ASSETS / "DejaVuSans-Bold.ttf"), max(8, round(size * self.k)))
        ImageDraw.Draw(self.image).text(
            (self.x + self.k * x, self.y + self.k * y), txt, font=font, fill=c, anchor="mm"
        )


def face(g, mood, mouth, t, look, blink):
    p, e, L = g.p, g.e, g.line
    p(
        "M-95 70 L-104 48 -112 54 -106 24 -132 41 -120 4 -148 15 Q-137 -32 -117 -47 L-144 -32 Q-131 -73 -89 -87 L-114 -91 Q-79 -119 -44 -112 L-55 -126 Q-4 -134 32 -118 L16 -134 Q68 -131 76 -98 Q117 -96 119 -55 L109 -64 108 -43 95 -52 84 40 -28 103 -84 114 -76 94 -96 100 Z",
        INK,
        2,
    )
    p(
        "M48 -106 Q91 -149 52 -160 Q78 -164 83 -145 Q84 -124 65 -106 M-88 -89 Q-139 -82 -145 -54 Q-127 -79 -86 -84",
        INK,
        1.2,
    )
    p(
        "M-77 -21 Q-57 -79 37 -89 L79 -82 Q91 -46 86 -2 L92 27 91 61 101 108 Q104 137 75 133 Q39 129 -15 104 L-63 67 Q-88 38 -77 -21 Z",
        SKIN,
        3.4,
    )
    p("M-77 -14 L-53 -14 -32 64 6 108 -38 89 -75 58 Z", SHADE, 0)
    p("M-55 23 Q-76 0 -91 21 Q-107 49 -68 65 L-48 57", SKIN, 3)
    p("M-83 38 Q-80 19 -63 35 L-70 47 M-51 40 L-32 86", None, 2)
    p(
        "M-89 7 L-51 27 -53 -20 Q-31 -36 -21 -69 L-24 -43 Q8 -55 35 -86 Q32 -68 9 -52 Q45 -59 65 -90 L56 -65 Q77 -78 73 -96 L91 -72 83 -105 -15 -113 -82 -73 Z",
        INK,
        2,
    )
    p("M-119 -36 L-99 -59 -65 -71 M-82 -79 L-58 -93 -30 -99 M-5 -108 L5 -111", None, 2.2, "#55423a")
    p("M-119 -3 L-108 -20 M-115 -39 L-104 -52 M-111 46 L-114 60 M92 -106 L105 -110 119 -104", None, 1.8)
    for i, (x, y) in enumerate(((6, 5), (69, -5))):
        r = 1 if i == 0 else -1
        y += 2 if mood == "sad" else 0
        h = y - 24 + BROWS[mood][i]
        tilt = (10 if mood == "frustrated" else -9 if mood in ("sad", "wry") else -3) * r
        g.p(
            f"M{x - 24} {h - tilt + 5} Q{x - 18} {h - tilt - 11} {x + 17} {h + tilt - 7} L{x + 23} {h + tilt + 1} Q{x - 7} {h - 1} {x - 24} {h - tilt + 5} Z",
            INK,
            1,
        )
        if blink or mood == "joy":
            p(f"M{x - 15} {y + 4} Q{x} {y - 6} {x + 13} {y + 3}", None, 3)
        else:
            if mood == "shock":
                e(x, y, 16, 17, PAPER, INK, 1.8)
            else:
                p(
                    f"M{x - 13} {y + 12} Q{x - 2} {y + 21} {x + 12} {y + 11} Q{x - 4} {y + 29} {x - 13} {y + 12}",
                    SHADE,
                    0,
                )
                L((x - 18, y - 2, x + 16, y - 6), 2.6)
            e(
                x + look,
                y + (6 if look > 3 else 1),
                3 if mood == "shock" else 4.3,
                4 if mood == "shock" else 5.5,
                INK,
            )
    p("M46 -19 L100 47 55 40 Z", SKIN, 0)
    p("M84 26 L100 47 50 39 Z", SHADE, 0)
    p("M45 -19 Q65 3 102 47 L52 39", None, 3)
    p("M-19 30 L-23 35 M-12 29 L-15 33 M-5 28 L-9 34 M79 14 L76 20", None, 1.4, SHADE)
    for x, y in [
        (-33, 56),
        (-20, 66),
        (-29, 72),
        (-16, 82),
        (-6, 89),
        (6, 100),
        (23, 105),
        (30, 111),
        (49, 116),
        (71, 122),
        (86, 124),
        (93, 117),
        (-25, 46),
    ]:
        L((x, y, x - 1.5, y + 5), 1.45)
    w, h = MOUTHS.get(mouth, MOUTHS["X"])
    x, y = 56, 70
    if h < 2:
        u = 10 if mood in ["warm", "joy", "wry"] else -9 if mood in ["sad", "frustrated"] else 0
        p(f"M30 {y - 2} Q44 {y + u} 77 {y - u / 2}", None, 3)
    else:
        e(x, y, w, h, INK, INK, 1.5)
        if mouth in "BCDGH":
            p(
                f"M{x - w * 0.83} {y - h * 0.45} Q{x} {y - h * 1.24} {x + w * 0.83} {y - h * 0.48} L{x + w * 0.6} {y - h * 0.05} {x - w * 0.7} {y - h * 0.05} Z",
                PAPER,
                0,
            )
        if mouth in "CDHE":
            e(x - 1, y + h * 0.52, w * 0.64, h * 0.3, "#ea7261")
    if mood == "shock":
        p("M-123 -88 L-153 -114 M-113 -104 L-123 -129 M-134 -73 L-164 -79", None, 4)
    if mood == "frustrated":
        p("M-34 -39 L-23 -35 -24 -26 M-32 -16 L-20 -24 -10 -19", None, 3, "#c83722")


def object_in_hand(g, action, u, t):
    p, e, L = g.p, g.e, g.line
    if action == "wallet":
        open_by = round(83 * min(1, u * 3))
        p(f"M-8 -58 L{-8 - open_by} -75 {-8 - open_by} 6 -8 20 66 6 68 -72 Z", "#793c2c")
        p(f"M-8 -24 L{-8 - open_by} -40 {-8 - open_by} 6 -8 20 66 6 66 -39 Z", "#ba6d49", 2)
        L((-8, -56, -8, 16), 2)
        if u > 0.38:
            x = -25 + 40 * sin(t * 6)
            y = -60 - min(90, (u - 0.38) * 170)
            e(x - 5, y - 5, 6, 8, PAPER, INK, 1)
            e(x + 5, y - 6, 5, 9, PAPER, INK, 1)
            e(x, y, 5, 3, INK)
            L((x, y + 9, x + 3, y + 14, x + 12, y + 17), 1.4)
    elif action == "bill":
        p("M-77 -136 L66 -126 59 18 -87 7 Z", PAPER)
        L((-60, -87, 45, -80), 3)
        for y in [-69, -58, -47, -36]:
            L((-62, y, 22, y + 6), 1.5)
        L((-29, -18, 39, -13), 4, "#cb4026")
    elif action in ("balance", "call"):
        p(
            "M-40 -111 Q-40 -122 -27 -122 L29 -122 Q40 -122 40 -110 L40 17 Q40 25 29 25 L-30 25 Q-40 25 -40 17 Z",
            "#263b42",
        )
        if action == "balance":
            p("M-33 -109 L33 -109 33 10 -33 10 Z", PAPER, 1)
            L((-24, -56, -12, -60, -4, -41, 4, -49, 22, -19, 11, -23), 4, "#ca3628")
            L((22, -19, 24, -32), 3, "#ca3628")
            e(0, 17, 3, 3, PAPER)
        else:
            e(-24, -104, 8, 8, INK, PAPER, 1.5)
            e(-24, -104, 2, 2, "#bacab2")
    elif action == "basketball":
        e(0, -55, 63, 63, "#e67436", INK, 4)
        p(
            "M-60 -33 Q-27 -54 57 -80 M-15 -115 Q-14 -89 20 4 M31 -110 Q-2 -68 49 -17 M-60 -72 Q1 -60 -23 2",
            None,
            3,
        )
    elif action == "sandwich":
        for y, col in [
            (0, "#de8e3f"),
            (-11, "#58813d"),
            (-20, "#c63125"),
            (-30, "#ffd659"),
            (-40, "#ecaa56"),
        ]:
            p(f"M-75 {y} L0 {y - 45} 79 {y - 4} 75 {y + 10} 4 {y + 20} -75 {y + 12} Z", col, 2.8)
        p("M-75 -40 L-5 -88 79 -44 3 -28 Z", "#fff1be", 2)
        L((-33, -58, -21, -60, -16, -54), 2)
    elif action == "coffee":
        e(41, -36, 22, 21, PAPER, INK, 3)
        e(44, -36, 12, 12, INK)
        p("M-44 -71 L39 -71 34 -5 Q5 14 -32 -3 Z", PAPER)
        e(-2, -71, 42, 8, "#643021", INK, 2)
        for j in (-13, 9):
            d = round(9 * sin(t * 5 + j))
            p(f"M{j} -85 Q{j + d} -96 {j} -107 T{j - d} -135", None, 3, PAPER)
    elif action == "passport":
        p("M-52 -120 L43 -124 48 8 -47 13 Z", "#753232")
        e(-2, -53, 21, 21, "#753232", "#e7b868", 2)
        e(-2, -53, 9, 21, "#753232", "#e7b868", 2)
        L((-23, -53, 19, -53), 2, "#e7b868")
    elif action == "luggage":
        p("M-31 117 L-31 -6 Q-32 -16 -20 -16 L22 -16 Q32 -16 32 -6 L32 114", None, 9)
        p("M-87 98 Q-94 69 -62 68 L64 68 Q85 69 85 93 L85 267 -87 267 Z", "#357576", 4)
        for wheel in (-59, 58):
            e(wheel, 278, 12, 13, INK)
            e(wheel, 278, 5, 5, PAPER)
        for a in range(-60, 74, 23):
            L((a, 91, a, 244), 4, "#205255")
        p("M-67 116 L-11 102 -5 132 -59 146 Z", "#fff1d4", 2)
        e(40, 175, 23, 23, "#e48541", PAPER, 3)
    if action in ["bill", "wallet", "balance", "passport", "coffee", "call", "luggage"]:
        p(
            "M-46 22 Q-68 0 -45 -27 Q-35 -37 -26 -28 L-8 -34 Q7 -36 2 -21 Q12 -16 5 -6 Q11 5 0 10 L-9 27 Z",
            SKIN,
            3,
        )
        p("M-22 -17 L2 -21 M-21 -4 L5 -6 M-18 8 L0 10", None, 1.6)
    else:
        p(
            "M-56 16 Q-46 -5 -54 -19 Q-55 -35 -45 -27 L-25 -1 26 1 Q48 -8 50 2 Q53 9 44 15 Q32 30 4 35 L-30 38 Z",
            SKIN,
            3,
        )
        p("M21 13 L47 9 M20 23 L41 19", None, 1.5)


# Old story rules describe props and locations. The RUNE character responds
# with facial acting and small gestures, without swapping in other artwork.
_REACTIONS = {
    "think": ("look up", "curious"),
    "skeptical": ("lean in", "skeptical"),
    "frustration": ("shake head", "frustrated"),
    "bill": ("look down", "worried"),
    "wallet": ("double take", "skeptical"),
    "balance": ("sigh", "unimpressed"),
    "call": ("listen", "warm"),
    "basketball": ("emphasize", "pleased"),
    "sit": ("idle", "neutral"),
    "laugh": ("laugh", "amused"),
}


def rune_controls(scene):
    action, mood = scene["action"], scene.get("mood")
    move, expression = _REACTIONS.get(action, ("present", "warm"))
    if scene.get("text", "").rstrip().endswith("?") and action in ("explain", "think", "sit"):
        return "question", mood if mood in rune.EMOTIONS else "curious"
    return (
        action if action in rune.MOVES else move,
        mood if mood in rune.EMOTIONS else expression,
    )


@lru_cache(maxsize=2)
def _actor(width, height):
    return rune.InkActor(width, height)


@lru_cache(maxsize=9)
def _still_mouth(code):
    # The still-frame API also accepts a single Rhubarb code.
    return SpeechTrack([dict(value=code, start=0, end=1)]).at(.5)


def _rune_frame(scene, t, mouth, width, intensity):
    height = width * 16 // 9
    place = scene["place"]
    if place in PLACES or place == "auto":
        image = Image.new("RGB", (width, height), "#f8ead4")
    else:
        image = background(place, width).crop((18, 18, width + 18, height + 18))
    move, emotion = scene["action"], scene.get("mood")
    if move not in rune.MOVES or emotion not in rune.EMOTIONS:
        move, emotion = rune_controls(scene)
    layer = _actor(width, height).render(
        max(0, t - scene["start"]),
        move=move,
        emotion=emotion,
        speech=_still_mouth(mouth) if isinstance(mouth, str) else mouth,
        framing=scene.get("framing", "bust"),
        entrance=scene.get("entrance", False),
        intensity=intensity,
        clock=t,
        previous_move=scene.get("previous_move"),
        previous_emotion=scene.get("previous_emotion"),
        previous_t=scene.get("previous_t", 0),
    )
    image.paste(layer, mask=layer)
    return image


def frame(scene, t, mouth="X", width=540, character="RUNE", intensity=1):
    if character == "RUNE":
        return _rune_frame(scene, t, mouth, width, intensity)
    a, place = scene["action"], scene["place"]
    u = t - scene["start"]
    v = scene.get("variant", 0)
    mood = scene["mood"]
    prop = a not in ("walk", "think", "laugh", "explain", "sit", "frustration")
    walk = a in ("walk", "luggage")
    q = intensity
    beat = sin(4.3 * t) + 0.45 * sin(6.4 * t)
    step = sin(8 * t)
    shift = round(11 * q * sin(u * 0.65 + v))
    w, h = width, width * 16 // 9
    if character in graphite.CARRY and place in PLACES:
        image = Image.new("RGB", (w,h), "#f8ead4")
        return graphite.composite(image, scene, u, mouth, character, intensity)
    bg = background(place, w)
    image = bg.crop((18 + shift, 18, 18 + shift + w, 18 + h))
    if character in graphite.CARRY:
        return graphite.composite(image, scene, u, mouth, character, intensity)
    red, dark, light = PALETTES[character]
    zoom = 0.79 if walk else 0.91 if a == "sit" else 1.02 if prop else 1.19 if v % 2 else 1.36
    if prop and not walk and v % 2:
        zoom += 0.078
    zoom += q * (0.028 * sin(0.9 * u) + 0.043 * exp(-6 * u))
    bob = q * (4 * beat + (abs(step) * 14 if walk else 0) + (7 * sin(t * 19) if a == "laugh" else 0))
    x = (189 if prop else 243) + q * (5 * sin(2 * t) + (min(85, u * 28) - 38 if walk else 0))
    y = (283 if walk else 350 if a == "sit" else 309) + bob
    g = Ink(image, x * w / 540, y * w / 540, zoom * w / 540)
    g.image = image
    p, e, L = g.p, g.e, g.line
    if walk:
        g.e(45, 772 - bob, 217, 9, "#655345")
        if a == "luggage" and "two" in scene.get("text", "").lower():
            g.origin(126, 474)
            p("M-24 89 L-24 9 31 9 31 89", None, 8)
            p("M-69 81 Q-70 62 -57 62 L70 62 70 278 -69 278 Z", "#b64c2c", 4)
            p("M-55 99 L43 99 43 228 -55 228 Z", "#d56d3f", 3)
            e(-42, 285, 10, 10, INK)
            g.origin()
    # Hips, trousers and shoes. Opposite legs advance with the arms.
    for side in [1, -1]:
        stride = side * 100 * step * q if walk else 0
        g.origin(side * 52, 419)
        knee = side * 16 + stride * 0.5 + (143 if a == "sit" else 0)
        foot = side * 27 + stride + (133 if a == "sit" else 0)
        lift = 43 * max(0, side * cos(8 * t)) * q if walk else 0
        ky = 44 if a == "sit" else 158 - lift * 0.65
        fy = ky + 157 - lift * 0.35
        points = (0, 0, knee, ky, foot, fy)
        L(points, 90, INK)
        L(points, 82, "#293942" if side == -1 else "#354e56")
        L((knee - 28, ky, foot - 30, fy), 5, "#526468")
        g.origin(side * 52 + foot, 419 + fy)
        p("M-41 -15 L29 -15 47 3 Q90 6 88 36 L-45 36 Z", PAPER, 4)
        L((-43, 24, 85, 24), 3)
    g.origin()
    if a == "sit":
        L((-138, 249, -138, 501, 112, 501), 23, INK)
        L((-138, 249, -138, 501, 112, 501), 15, "#a97046")
    p(
        "M-80 126 Q-148 79 -178 174 L-191 234 -140 275 -125 391 -140 468 Q-29 497 121 464 L103 361 126 265 Q159 162 94 158 L42 128 Z",
        red,
        4,
    )
    p("M-133 226 Q-60 247 -66 349 L-19 462 -132 458 -109 394 Z", dark, 0)
    p(
        "M-128 434 L-62 358 51 355 103 429 M-129 457 Q-14 478 112 446 M-110 341 L-82 367 M-87 420 L-73 404",
        None,
        2,
    )
    p("M-149 168 Q-105 116 67 192 L47 268 -107 207 Z", INK)
    p("M-57 50 L-72 172 33 237 52 89 Z", SKIN)
    p("M-41 74 L40 184 49 94 Z", INK, 0)
    p("M-22 125 L4 188", None, 2)
    p(
        "M-154 175 Q-101 128 45 248 L103 170 Q141 161 137 215 L117 244 93 210 46 281 Q-76 179 -137 213 L-158 236 -177 232",
        red,
        3,
    )
    p("M-160 162 Q-131 97 -87 132 M-145 183 Q-62 147 33 245", None, 5, light)
    for dx in (27, 68):
        e(dx, 255, 5, 6, INK)
        L((dx, 255, dx + q * 6 * sin(4 * t), 316 + dx % 13), 5, PAPER)
    if a == "walk":
        sleeve_x = 115 - 90 * step * q
        L((70, 260, sleeve_x, 485), 67, INK)
        L((70, 260, sleeve_x, 485), 60, red)
        e(sleeve_x, 501, 25, 34, SKIN, INK, 3)
    # Far sleeve and articulated prop arm.
    rise = 65 * exp(-9 * u) * q
    hx = 190 if prop else 138
    hy = 213 + rise + q * 9 * beat
    if a == "call":
        hx, hy = -58, 109 + rise
    if a == "luggage":
        hx, hy = 215, 474 - bob
    if a == "sandwich":
        hx -= q * 32 * min(1, u)
        hy -= q * 62 * min(1, u)
    if a == "basketball":
        hy = 215 - abs(sin(u * 5)) * 91 * q
    if a in ("wallet", "bill", "balance", "passport"):
        hy += 22
    if a == "think":
        hx, hy = 74, 150 + rise
    if a == "frustration":
        hx, hy = 130, 42 + rise
    if a in ("explain", "sit", "laugh", "walk"):
        hy = (367 if walk else 265) + q * (32 * sin(t * 4) + 15 * sin(8 * t))
        hx = 155 + q * (55 * step if walk else 18 * sin(t * 2))

    def sleeve(pts):
        for thickness, color in [(72, INK), (65, red)]:
            L(pts[:4], thickness, color)
            L(pts[2:], thickness, color)
            for ix in (2, 4):
                e(pts[ix], pts[ix + 1], thickness / 2, thickness / 2, color)
        L((pts[-2] - 18, pts[-1] - 8, pts[-2] + 18, pts[-1] + 8), 5, dark)

    if a not in ("call", "walk"):
        sleeve((86, 232, 122, 337, hx - 34, hy + 42))
        g.origin(hx, hy)
        if prop:
            object_in_hand(g, a, u, t)
        elif a == "think":
            p(
                "M-49 49 L-41 -6 Q-42 -33 -29 -43 Q-22 -49 -20 -31 L-22 -18 12 -15 Q24 -12 18 -4 L10 19 -7 52 Z",
                SKIN,
            )
        else:
            p(
                "M-49 42 L-50 11 -57 -22 Q-48 -36 -37 -7 L-11 -29 12 -55 Q23 -64 24 -48 L12 -28 36 -47 Q52 -51 44 -34 L33 -20 Q55 -30 53 -15 L25 14 -15 29 -18 52 Z",
                SKIN,
            )
            p("M-6 -9 L14 -29 M7 -1 L33 -20 M-36 -7 Q-15 -10 -17 8", None, 2)
    g.origin(
        3 * beat * q,
        -5 * abs(beat) * q,
        q
        * (
            0.036 * beat
            + (0.13 if a in ["bill", "wallet", "balance", "think"] else -0.09 if a == "laugh" else 0)
        ),
    )
    blink = (t + 1.2) % 3.27 < 0.112 or 1.66 < t % 7.1 < 1.74
    if a in ("bill", "wallet", "balance") and u > 0.48:
        mood = "shock" if u < 1.4 else "frustrated"
    if a == "sandwich" and u < 0.65:
        mood = "warm"
    face(g, mood, mouth, t, 6 if prop else (-4 if sin(t * 2) < -0.3 else 1), blink)
    g.origin()
    if walk or a == "call":
        p("M-146 221 Q-192 243 -164 303 L-114 314 -72 259 Q-66 211 -146 221", red, 3)
    else:
        p("M-144 222 Q-203 247 -179 387 L-162 498 -52 479 Q-95 414 -87 313 Q-82 245 -109 229", red, 4)
        p("M-144 237 Q-198 278 -163 388 M-155 397 L-150 421", None, 5, light)
        p("M-164 352 L-136 370 -151 368 M-89 331 L-107 352 M-138 432 L-93 416", None, 2)
    if not walk and a != "call":
        p("M-97 406 L-52 391 Q-35 390 -16 409 L-18 427 -76 448 Z", SKIN, 3)
        p("M-60 363 L43 359 85 430 -29 446 -49 414 Z", red, 0)
        p("M-55 364 L-44 410 -26 442", None, 3)
        p("M-181 367 Q-179 421 -152 454 L-62 448 -77 382 -130 391", red, 3)
        L((-84, 388, -73, 445), 4, dark)
    if a == "call":
        sleeve((-126, 271, -152, 326, -95, hy + 38))
        g.origin(hx, hy)
        object_in_hand(g, a, u, t)
    if walk:
        g.origin()
        sleeve((-137, 295, -121 + step * 40 * q, 405, -112 + step * 105 * q, 494))
        g.origin(-111 + step * 105 * q, 508)
        p("M-23 -4 L21 -4 27 14 Q34 27 23 28 Q19 49 2 42 Q-9 48 -15 36 Q-29 36 -27 17 Z", SKIN, 3)
        p("M9 38 L8 27 M-8 40 L-11 28 M24 27 L16 22", None, 2)
        g.origin()
    g.d.flush()
    if a in ("balance", "bill", "passport"):
        g.label(
            hx - 5,
            hy - (104 if a == "bill" else 86),
            {"bill": "TUITION", "balance": "BANK", "passport": "PASSPORT"}[a],
            15 if a != "passport" else 11,
            PAPER if a == "passport" else INK,
        )
    return image


def preview(character, place, action, emotion="auto", framing="bust"):
    scene = dict(action=action, place=place, start=0, mood="wry")
    if character == "RUNE":
        scene["action"], scene["mood"] = rune_controls(scene)
        if emotion != "auto":
            scene["mood"] = emotion
        scene["framing"] = framing
        return frame(scene, .42, "X", 540, character)
    return frame(scene, 1.24, "X", 540, character)
