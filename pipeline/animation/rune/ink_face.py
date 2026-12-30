"""Facial cels registered to the upright, terracotta RUNE model.

Space is native plate pixels. Sculpt the brows and beard along the original
ink, then ink each lid over an independent iris and clip teeth and tongue
between the two lip contours. No voice control reaches the upper face.
"""

import numpy as np
import cv2


def _ramp(v):
    u = np.clip(v, 0, 1)
    return u * u * (3 - 2 * u)


def _ink(layer, alpha, color):
    layer += alpha[..., None] * (np.asarray(color, dtype="f") - layer)


def _oval(v):
    return np.exp(-v * v)


def _grid(x, y, w, h):
    v, u = np.indices((h, w), dtype="f")
    return u + x, v + y, np.s_[y : y + h, x - 335 : x - 335 + w]


def _shift(src, x, y, dx, dy):
    return cv2.remap(src, (x - 335 - dx).astype("f"), (y - dy).astype("f"), cv2.INTER_CUBIC)


def _eye(dst, far, amount, gx, gy, slope):
    # Eyelash curvature, tear duct and lower lid differ between the near
    # and far eye. Narrow the far iris as it goes behind the nose.
    if far:
        x, y, where = _grid(561, 148, 30, 46)
        t = (x - 563.5) / 23
        line = 168 + 6 * t
        mask = _ramp((x - 564.0 - 0.22 * np.maximum(0, y - 169)) / 1.6) * _ramp(
            (586.4 - x - 0.16 * np.maximum(0, 173 - y)) / 2
        )
        mask *= _ramp((y - 154) / 6) * _ramp((188 - y) / 5)
        iris_x, iris_y, r = 568.7, 173, 9.75
        skin = [251, 178, 119]
    else:
        x, y, where = _grid(488, 132, 62, 54)
        t = (x - 496) / 43.5
        line = 156.5 + 13.5 * t
        mask = (
            _ramp((x - 492) / 5)
            * _ramp((544 - x) / 5)
            * _ramp((y - 134) / 6)
            * _ramp((180 - y) / 6)
        )
        iris_x, iris_y, r = 514, 158, 10.6
        skin = [252, 185, 131]
    shape = np.maximum(0, 4 * t * (1 - t))
    side = t * 2 - 1
    openness = amount
    skew = slope * (1 if far else -1) * 0.43
    # Arc on closing lids, and a crease following the lash line.
    bottom = line + shape * ((6 if far else 4) * openness - 2 * (1 - min(1, openness)))
    top = bottom - shape**0.79 * openness * ((15 if far else 15.3) + skew * side)
    span = _ramp(shape * 6)
    fill = np.full((*x.shape, 3), skin, dtype="f")
    _ink(fill, _ramp((top - y + 3) / 11) * 0.72, [190, 118, 78])
    _ink(fill, _oval((y - top + 6 * shape - 1) / 1.05) * span * 0.75, [99, 47, 23])
    _ink(fill, _oval((y - bottom - 5) / 1.4) * span * 0.45, [161, 84, 40])
    eye = np.full_like(fill, [255, 241, 218])
    dx = (x - iris_x - gx * (4 if far else 6)) * (1.12 if far else 1)
    dy = y - iris_y - gy * 4
    dist = np.hypot(dx, dy)
    _ink(eye, _ramp(r + 0.7 - dist), [42, 21, 12])
    _ink(eye, _ramp(r - 1 - dist), [125, 65, 30])
    _ink(eye, _ramp((dy - 1) / 6) * _ramp(r - 1 - dist), [157, 87, 43])
    _ink(eye, _ramp(4.5 - dist), [32, 14, 8])
    _ink(eye, _ramp((4 - y + top) / 3) * 0.26, [59, 21, 6])
    _ink(eye, _ramp(2.0 - np.hypot(dx - 4, dy + 1.2)), [255, 249, 221])
    _ink(fill, span * _ramp(y - top + 0.4) * _ramp(bottom - y + 0.5), eye)
    _ink(fill, span * _ramp(1.5 - abs(y - bottom)) * 0.75, [71, 33, 17])
    thickness = 1.1 + 1.25 * shape
    _ink(
        fill,
        _ramp(thickness + 0.45 - abs(y - top)) * _ramp((t + 0.015) * 24) * _ramp((1.025 - t) * 24),
        [32, 15, 8],
    )
    dst[where] = np.rint(dst[where] * (1 - mask[..., None]) + fill * mask[..., None])


def _brow(dst, src, far, lift, slope):
    x, y, where = _grid(557, 119, 42, 47) if far else _grid(483, 100, 82, 58)
    side = (578 - x) / 13 if far else (x - 521) / 31
    edge = (
        _ramp((x - 563) / 11) * _ramp((594 - x) / 7)
        if far
        else _ramp((x - 483) / 7) * _ramp((564 - x) / 6)
    )
    skin = 0.52 if far else 0.62
    shift = np.clip((lift + side * slope) * skin, -8, 12) * edge
    base = 146 + side * 6 if far else 123 + side * 5 + np.abs(side) * 11
    # When a brow lifts, widen the support toward the hairline. The other
    # side follows the lid, preserving the crease under a frown.
    if not far:
        base += 6 * _ramp((502 - x) / 13)
    strength = _ramp((y - base + 28 - np.minimum(0, -shift)) / 18) * _ramp(
        (base + 22 - y + np.maximum(0, -shift)) / 12
    )
    moved = _shift(src, x, y, 0, -shift * strength)
    blend = (
        _ramp(edge * 3)
        * _ramp((base + 16 + np.maximum(0, -shift) - y) / 7)
        * _ramp((y - base + 34) / 9)
    )
    dst[where] = np.rint(dst[where] * (1 - blend[..., None]) + moved * blend[..., None])


def _mouth(dst, src, smile, rest, slant, s):
    activity = float(s.get("activity", float(bool(s))))
    jaw = min(1, float(s.get("open", 0)) + rest * (1 - activity))
    spread = s.get("wide", 0.5)
    pucker = s.get("round", 0) + (1 - activity) * min(0.7, rest) * max(0, 1 - abs(smile) * 2)
    teeth = s.get("teeth", 0) + (1 - activity) * min(1, rest * 4) * max(0, smile)
    bite = s.get("bite", 0)
    tongue = s.get("tongue", 0)
    x, y, where = _grid(476, 189, 112, 93)
    # Work along the same 15-degree smile line as the model drawing.
    u = 0.965926 * (x - 537) + 0.258819 * (y - 221)
    v = -0.258819 * (x - 537) + 0.965926 * (y - 221)
    edge = _ramp((40 - abs(u)) / 9) * _ramp((v + 13) / 8) * _ramp((44 - v) / 14)
    push = ((1 - smile) * 2.1 + slant * u * 0.045) * np.minimum(1, (u / 30) ** 2) * _oval(v / 14)
    down = push + 14 * jaw * _ramp((v - 4) / 16) * _oval(u / 26)
    tighten = (1.1 * (1 - smile) + 1.25 * pucker) * np.clip(u / 31, -1, 1) * _oval(v / 14)
    layer = _shift(
        src, x, y, (-tighten * 0.966 - down * 0.259) * edge, (down * 0.966 - tighten * 0.259) * edge
    ).astype("f")
    # Remove the old lip seam while retaining the original moustache.
    origin = v - down * edge - (3.6 - 4 * ((u + tighten * edge) / 32) ** 2)
    clear = _ramp((4 - abs(origin)) / 1.7) * _ramp((34 - abs(u + tighten * edge)) / 4)
    _ink(layer, clear, [254, 185, 130])
    radius = min(33.5, 27 + 5 * smile + 9 * (spread - 0.5) - 15 * pucker - 2 * bite)
    ratio = (u - 2 * pucker) / radius
    span = _ramp((1.04 - abs(ratio)) * 11)
    dome = np.maximum(0, 1 - ratio**2)
    top = (
        3.7 - (4.7 if smile >= 0 else 7) * smile * ratio**2 + slant * ratio * 3.7 - 2.6 * jaw * dome
    )
    top += 0.55 * np.sin(ratio * 4) * dome + 2.5 * pucker * ratio**2
    bottom = top + (21 * jaw + 7 * pucker * jaw + 1.7 * bite) * dome ** (0.87 - 0.43 * pucker)
    cavity = np.full_like(layer, [54, 20, 14])
    _ink(
        cavity,
        _ramp((v - bottom + 4 + 7 * tongue + 0.12 * jaw * 21 - 6 * ratio**2) / 1.6),
        [183, 75, 62],
    )
    _ink(
        cavity, _ramp((v - bottom + 1 + 6 * tongue + 2 * jaw - 6 * ratio**2) / 1.6), [243, 130, 103]
    )
    row = top + (1.3 + teeth * 6 + bite * 2 - 2 * tongue) * dome**0.4
    _ink(
        cavity,
        _ramp(row - v + 0.5) * _ramp((teeth - 0.09) / 0.23) * _ramp((0.90 - abs(ratio)) * 12),
        [255, 238, 211],
    )
    _ink(
        layer,
        span * _ramp((v - bottom - 2) / 2) * _oval((v - bottom - 4) / 1.8) * 0.42,
        [188, 102, 60],
    )
    _ink(layer, _ramp(v - top + 0.5) * _ramp(bottom - v + 0.5) * span, cavity)
    _ink(layer, _ramp(1.65 - abs(v - bottom)) * span, [73, 32, 18])
    _ink(layer, _ramp(1.85 - abs(v - top)) * span, [53, 22, 12])
    _ink(layer, _oval((abs(u - 2 * pucker) - radius) / 1.64) * _oval((v - top) / 2.3), [61, 27, 14])
    dst[where] = np.rint(layer).astype("uint8")


class InkFace:
    def __init__(self, rgb):
        self.plate = np.ascontiguousarray(rgb[:320, 335:620, :3])

    def draw(self, pose, blink, gaze, speech):
        smile, rest, slant, lid, far_lid, lift, far_lift, tilt, far_tilt = map(float, pose)
        gx, gy = map(float, gaze)
        result = self.plate.copy()
        for far in (False, True):
            slope = far_tilt if far else tilt
            _eye(result, far, (far_lid if far else lid) * (1 - float(blink)), gx, gy, slope)
            _brow(result, self.plate, far, far_lift if far else lift, slope)
        _mouth(result, self.plate, smile, rest, slant, speech or {})
        return result
