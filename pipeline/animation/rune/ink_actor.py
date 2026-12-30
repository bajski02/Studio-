"""Animation on the approved clean-line character. Use recording seconds for clock.

The figure stays on a single plate. Below each elbow the sleeves and hands
have separate UV maps so their movements can never stretch the bag or pants.
"""

from functools import lru_cache
import cv2
import numpy as np
from PIL import Image
from .actor import ROOT, _rgba, _straight, _rotate
from .motion import sample
from .face import ease
from .ink_face import InkFace

SOURCE = ROOT / "ink"
# centre, design width, design height, top margin
CAMERAS = {
    "full": (478, 880, 1596, 40),
    "medium": (478, 746, 1040, 45),
    "bust": (485, 478, 824, 40),
    "face": (497, 342, 475, 38),
}


@lru_cache(1)
def _load():
    rgb = np.array(Image.open(SOURCE / "stevan.webp").convert("RGB"))
    alpha = np.array(Image.open(SOURCE / "matte.png").convert("L"))
    plate = _rgba(rgb, alpha)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype("f")
    y, x = np.indices(alpha.shape, dtype="f")
    edge = ease((cv2.GaussianBlur(gray, (0, 0), 4) - gray) / 52)
    pencil = (
        0.55 * y / 1536
        + 0.09 * (1 + np.sin(y * 0.055 + x * 0.004))
        + 0.19 * (1 - edge)
        + 0.035 * (1 + np.sin((x + y * 0.63) * 0.74))
    )
    return plate, InkFace(rgb), pencil


def _body(x, y, m, jaw):
    lean, rise, tilt, slide, drop, arm, wrist = m
    weight = ease((1040 - y) / 230)
    u, v = _rotate(x, y, 486, 815, lean)
    x = x + weight * (u - x)
    y = y + weight * (v - y) + rise * ease((846 - y) / 390)
    # Nape, behind the jaw. Keep facial landmarks on the same rigid plane.
    h = ease((348 - y) / 80) * ease((x - 362) / 76 + (247 - y) / 72)
    u, v = _rotate(x - slide, y - drop, 478, 272, tilt)
    x = x + h * (u - x)
    y = y + h * (v - y)
    y -= (
        jaw
        * 4.1
        * ease((y - 234) / 26)
        * ease((300 - y) / 26)
        * ease((x - 443) / 54)
        * ease((599 - x) / 29)
    )
    return x, y


LEFT = np.interp(
    np.arange(960),
    [578, 590, 610, 635, 655, 675, 700, 725, 740, 780, 870, 890, 920, 955],
    [350, 347, 345, 351, 350, 340, 333, 326, 325, 320, 328, 325, 314, 312],
).astype("f")
RIGHT = np.interp(
    np.arange(960),
    [578, 635, 652, 663, 672, 689, 705, 720, 730, 737, 745, 751, 758, 776, 940],
    [655, 655, 652, 644, 628, 631, 636, 643, 647, 646, 643, 642, 635, 648, 654],
).astype("f")


def _limbs(x, y, arm, wrist):
    # Blend over the long sleeves. Joint influence is gated to the moving
    # side of the body. The exact body cut is made after grid interpolation.
    right = x > 480
    out, inward, flick = max(0, -arm), max(0, arm), max(0, wrist) * 0.4
    u, v = _rotate(x, y, 678, 598, -out * 1.55 - inward * 0.42 - flick)
    l, k = _rotate(x, y, 282, 598, out * 0.85 + inward * 0.87 + flick)
    u, v = np.where(right, u, l), np.where(right, v, k)
    w = np.where(right, ease((y - 658) / 132), ease((y - 578) / 130))
    u = x + w * (u - x)
    v = y + w * (v - y)
    hx, hy = _rotate(u, v, 694, 795, float(wrist))
    lx, ly = _rotate(u, v, 267, 797, -float(wrist) * 0.75)
    hand = ease((v - 755) / 65)
    return u + hand * (np.where(right, hx, lx) - u), v + hand * (np.where(right, hy, ly) - v)


class InkActor:
    def __init__(self, width, height):
        self.width, self.height = int(width), int(height)
        self.base, self.face, self.pencil = _load()

    @lru_cache(8)
    def _camera(self, framing):
        center, w, h, pad = CAMERAS[framing]
        s = min(self.width / w, self.height / h)
        gx, gy = round(self.width / (s * 3)), round(self.height / (s * 3))
        ox = center - self.width / (2 * s)
        yy, xx = np.indices((gy, gx), dtype="f")
        x = (xx + 0.5) * self.width / gx / s + ox
        y = (yy + 0.5) * self.height / gy / s - pad
        dx = (np.arange(self.width, dtype="f") + 0.5) / s + ox
        dy = (np.arange(self.height, dtype="f")[:, None] + 0.5) / s - pad
        return x, y, dx, dy, s

    def render(
        self,
        t,
        move="present",
        emotion="warm",
        speech=None,
        framing="bust",
        entrance=False,
        intensity=1.0,
        previous_move=None,
        previous_emotion=None,
        clock=None,
        previous_t=0.0,
    ):
        t = max(0.0, float(t))
        speech = speech or {}
        m, pose, blink, gaze = sample(
            t,
            t if clock is None else clock,
            move,
            emotion,
            intensity,
            previous_move,
            previous_emotion,
            previous_t or 0.0,
        )
        jaw = min(
            1.0, speech.get("open", 0) + pose[1] * (1 - speech.get("activity", float(bool(speech))))
        )
        x, y, dx, dy, s = self._camera(framing)
        u, v = _body(x, y, m.astype("f"), float(jaw))

        def grid(d):
            return cv2.resize(
                d.astype("f"), (self.width, self.height), interpolation=cv2.INTER_CUBIC
            )

        mx, my = dx + grid(u - x), dy + grid(v - y)
        # Negative space between arm and torso. Where they touch, follow
        # the existing outer contour of the bag and the tucked cuff.
        if v.max() > 550:
            ix, iy = _limbs(u, v, *m[5:])
            ax, ay = dx + grid(ix - x), dy + grid(iy - y)

            def arms(a, b):
                yi = b.round().astype(np.int32).clip(0, 959)
                return (b > 578) & (b < 958) & ((a < LEFT[yi]) | (a > RIGHT[yi]))

            before = arms(mx, my)
            after = arms(ax, ay)
            mx[before & ~after] = -10
            mx[after] = ax[after]
            my[after] = ay[after]
        art = self.base.copy()
        art[:320, 335:620] = _rgba(
            self.face.draw(pose, blink, gaze, speech), self.base[:320, 335:620, 3]
        )
        k = 1
        while s * k < 0.59 and k < 8:
            art = cv2.pyrDown(art)
            k *= 2
        im = cv2.remap(art, mx / k, my / k, cv2.INTER_CUBIC)
        if entrance and t < 0.48:
            order = cv2.remap(self.pencil, mx, my, cv2.INTER_LINEAR)
            im = np.rint(im * ease((t / 0.48 * 1.07 - order) / 0.063)[:, :, None]).astype("uint8")
        return _straight(im)
