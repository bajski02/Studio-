"""Single-strap RUNE actor. Rig coordinates are the unscaled 1024x1536 plate.

Use Actor(width, height).render(seconds, speech=track.at(seconds)). The
result is a transparent straight-alpha PIL image. No frame history is needed.
"""

from functools import lru_cache
from pathlib import Path
from math import cos, sin, radians
import cv2
import numpy as np
from PIL import Image
from .face import Face, ease
from .motion import sample

ROOT = Path(__file__).resolve().parents[3] / "assets/characters/rune"
# Horizontal centre, design width, design height, headroom.
_CAMERAS = {
    "bust": (464, 435, 753, 31),
    "face": (475, 307, 480, 24),
    "medium": (647, 736, 1025, 87),
    "full": (554, 949, 1640, 47),
}


def _rgba(color, alpha):
    return np.dstack(
        (cv2.multiply(color, np.repeat(alpha[:, :, None], 3, axis=2), scale=1 / 255), alpha)
    )


def _straight(im):
    # Pillow handles 8-bit premultiplied edges in a single pass.
    return Image.frombuffer("RGBa", im.shape[1::-1], im, "raw", "RGBa", 0, 1).convert("RGBA")


@lru_cache(1)
def _plates():
    art = np.array(Image.open(ROOT / "stevan.webp").convert("RGB"))
    alpha = np.array(Image.open(ROOT / "silhouette.png").convert("L"))
    # Build one mip pyramid. Always interpolate premultiplied color, even
    # around the fine flyaways and narrow gap between the fingers.
    base = _rgba(art, alpha)
    levels = [base]
    for _ in range(3):
        levels.append(cv2.pyrDown(levels[-1]))
    head = cv2.resize(art[:300, 330:575], (735, 900), interpolation=cv2.INTER_LANCZOS4)
    y, x = np.indices(head.shape[:2], dtype="f")
    x = 330 + (x - 1) / 3
    y = (y - 1) / 3
    fade = ease((x - 401) / 14) * ease((570 - x) / 8) * ease((y - 75) / 14) * ease((259 - y) / 12)
    return levels, Face(head), fade


@lru_cache(1)
def _pencil():
    paper = np.array(Image.open(ROOT / "stevan.webp").convert("L"), dtype="f")
    y, x = np.indices(paper.shape, dtype="f")
    # Outline first, short alternating contour strokes, then diagonal fill.
    dark = cv2.GaussianBlur(paper, (0, 0), 3) - paper
    line = np.maximum(ease(dark / 44), ease((97 - paper) / 66))
    sweep = (1 + np.sin(0.061 * y + 0.003 * x)) * 0.5
    return (
        0.62 * y / 1536
        + 0.096 * sweep
        + 0.23 * (1 - line)
        + 0.051 * (0.5 + 0.5 * np.sin((x + 0.7 * y) * 0.82))
    )


def _rotate(x, y, cx, cy, degrees):
    t = radians(degrees)
    return cx + (x - cx) * cos(t) + (y - cy) * sin(t), cy - (x - cx) * sin(t) + (y - cy) * cos(t)


def _bones(x, y, controls, jaw):
    # Inverse skinning. Parent transforms are undone before their children.
    # Restrict blends to cloth folds and the neck, never across facial features.
    lean, rise, angle, slide, drop, arm, wrist = controls
    weight = ease((875 - y) / 226)
    sx, sy = _rotate(x, y, 463, 722, lean)
    x = x + (sx - x) * weight
    y = y + (sy - y) * weight + rise * ease((695 - y) / 340)
    a = ease((x - 607) / 65) * ease((x + 0.52 * y - 835) / 98) * ease((742 - y) / 92)
    u, v = _rotate(x, y, 654, 556, arm)
    hand = ease((u - 766) / 55)
    hx, hy = _rotate(u, v, 794, 466, wrist)
    # Follow-through at the knuckles and thumb, in wrist-local space.
    flex = arm * 0.19 - wrist * 0.24
    fingers = ease((hx - 875) / 58)
    thumb = ease((408 - hy) / 39) * ease((915 - hx) / 40)
    fx, fy = _rotate(hx, hy, 884, 437, flex)
    tx, ty = _rotate(hx, hy, 849, 407, -flex)
    hx = hx + fingers * (fx - hx) + thumb * (tx - hx)
    hy = hy + fingers * (fy - hy) + thumb * (ty - hy)
    x = x + a * (u - x + hand * (hx - u))
    y = y + a * (v - y + hand * (hy - v))
    # Neck follows the head up to the hood. Chin can drop independently
    # while the hair, eye line and upper lip stay on the same pin.
    h = ease((314 - y) / 64) * ease((x - 352) / 64 + (238 - y) / 57)
    u, v = _rotate(x - slide, y - drop, 465, 238, angle)
    x = x + (u - x) * h
    y = y + (v - y) * h
    y = y + (0.78 - jaw) * 4.5 * ease((y - 229) / 27) * ease((295 - y) / 23) * ease(
        (x - 425) / 43
    ) * ease((550 - x) / 20)
    return x, y


class Actor:
    def __init__(self, width, height):
        self.width, self.height = int(width), int(height)
        self.levels, self.face, self.fade = _plates()

    @lru_cache(8)
    def _camera(self, framing):
        center, w, h, pad = _CAMERAS[framing]
        s = min(self.width / w, self.height / h)
        # Control grid in pixel centres. Upscale displacements, so an
        # identity transform stays exact at the image boundary.
        gx, gy = max(4, round(self.width / (3 * s))), max(4, round(self.height / (3 * s)))
        ox = center - self.width / (2 * s)
        yy, xx = np.indices((gy, gx), dtype="f")
        x = (xx + 0.5) * self.width / gx / s + ox
        y = (yy + 0.5) * self.height / gy / s - pad
        dst_x = (np.arange(self.width, dtype="f") + 0.5) / s + ox
        dst_y = (np.arange(self.height, dtype="f")[:, None] + 0.5) / s - pad
        level = min(3, max(0, int(np.floor(np.log2(1.25 / s)))))
        return x, y, dst_x, dst_y, s, level, pad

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
        t = max(float(t), 0.0)
        speech = speech or {}
        controls, pose, blink, gaze = sample(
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
            1, speech.get("open", 0) + pose[1] * (1 - speech.get("activity", float(bool(speech))))
        )
        x, y, dx, dy, s, level, pad = self._camera(framing)
        u, v = _bones(x, y, controls.astype("f"), jaw)
        size = self.width, self.height
        mx = cv2.resize((u - x).astype("f"), size, interpolation=cv2.INTER_CUBIC) + dx
        my = cv2.resize((v - y).astype("f"), size, interpolation=cv2.INTER_CUBIC) + dy
        k = 2**level
        im = cv2.remap(self.levels[level], mx / k, my / k, cv2.INTER_CUBIC)
        # A dedicated high-resolution facial plate goes through the identical
        # inverse camera and skeleton exactly once. Keep the source matte.
        n = min(self.height, int((pad + 294) * s) + 1)
        xx, yy = mx[:n], my[:n]
        roi = (xx > 401) & (xx < 570) & (yy > 75) & (yy < 259)

        head = self.face.draw(pose, blink, gaze, speech)
        if s < 1.55:
            head = cv2.GaussianBlur(head, (0, 0), min(6.0, 1.06 / s))
        # Keep work local to the visible face.
        bounds = cv2.boundingRect(roi.view("uint8"))
        left, top, w, h = bounds
        if w and h:
            region = np.s_[top : top + h, left : left + w]
            fx = (xx[region] - 330) * 3 + 1
            fy = yy[region] * 3 + 1
            detail = cv2.remap(head, fx, fy, cv2.INTER_CUBIC)
            fade = cv2.remap(self.fade, fx, fy, cv2.INTER_LINEAR)
            rgba = im[region]
            alpha = cv2.extractChannel(rgba, 3)
            new = cv2.multiply(detail, cv2.cvtColor(alpha, cv2.COLOR_GRAY2RGB), scale=1 / 255)
            old = cv2.cvtColor(rgba, cv2.COLOR_RGBA2RGB)
            im[region] = cv2.cvtColor(cv2.blendLinear(old, new, 1 - fade, fade), cv2.COLOR_RGB2RGBA)
            cv2.insertChannel(alpha, im[region], 3)
        if entrance and t < 0.49:
            order = cv2.remap(_pencil(), mx, my, cv2.INTER_LINEAR)
            im = np.rint(im * ease((t / 0.49 * 1.07 - order) / 0.064)[:, :, None]).astype("uint8")
        return _straight(im)
