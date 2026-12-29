"""Pencil facial cels. Work at 3x the plate resolution, in the local axes
of each feature. Draw from continuous contours, including the closed poses.
Only the ink and skin inside a feature's mask change between drawings.
"""

import cv2
import numpy as np


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def ramp(x, center, feather):
    return ease(0.5 + (x - center) / feather)


def bell(x, scale):
    return np.exp(-((x / scale) ** 2))


def paint(im, alpha, color):
    # Stroke opacity is identical on all three colour channels.
    delta = cv2.subtract(np.full_like(im, color) if isinstance(color, (list, tuple)) else color, im)
    cv2.add(im, cv2.multiply(delta, cv2.merge([np.asarray(alpha, dtype="f")] * 3)), dst=im)


class Patch:
    def __init__(self, plate, center, w, h):
        self.w, self.h = w, h
        self.matrix = cv2.getRotationMatrix2D(center, 12, 1)
        self.matrix[:, 2] += [w / 2 - center[0], h / 2 - center[1]]
        self.paper = cv2.warpAffine(plate, self.matrix, (w, h), flags=cv2.INTER_CUBIC).astype("f")
        y, x = np.indices((h, w), dtype="f")
        self.x, self.y = x - w / 2, y - h / 2
        # Grain is registered to paper, never regenerated per frame.
        rng = np.random.default_rng(w)
        self.grain = cv2.GaussianBlur(rng.normal(size=x.shape).astype("f"), (5, 5), 1.2) * 8
        self.grain += rng.normal(size=x.shape).astype("f") * 1.1

    def polygon(self, points, sigma):
        m = np.zeros((self.h, self.w), "f")
        cv2.fillPoly(m, [np.int32(points) + [self.w // 2, self.h // 2]], 1)
        return cv2.GaussianBlur(m, (0, 0), sigma)

    def place(self, plate, pixels, mask):
        x, y, w, h = self.rect
        pixels = np.clip(
            cv2.GaussianBlur(pixels.astype("f"), (7, 7), 1.25) + 1.45 * self.grain[..., None],
            0,
            255,
        )
        tile = np.dstack((pixels * mask[..., None], mask))
        layer = cv2.warpAffine(tile, self.inv, (w, h))
        dst = plate[y : y + h, x : x + w]
        dst[:] = np.minimum(255, layer[:, :, :3] + dst * (1 - layer[:, :, 3:4]) + 0.5)

    def register(self, plate):
        inv = cv2.invertAffineTransform(self.matrix)
        points = (
            np.float32([[0, 0], [self.w, 0], [0, self.h], [self.w, self.h]]) @ inv[:, :2].T
            + inv[:, 2]
        )
        a, b = np.maximum(0, np.floor(points.min(0)).astype(int))
        c, d = np.minimum(plate.shape[1::-1], np.ceil(points.max(0)).astype(int))
        self.rect = a, b, c - a, d - b
        inv[:, 2] -= [a, b]
        self.inv = inv


class Brow(Patch):
    """Keep the graphite hairs, taper and irregularity of the actual eyebrows."""

    def __init__(self, plate, far):
        self.far = far
        super().__init__(plate, (660, 411) if far else (490, 364), 146 if far else 240, 158)
        self.register(plate)
        x, y = self.x, self.y
        if far:
            region = [
                (-31, 24),
                (-31, -9),
                (-12, -22),
                (19, -20),
                (32, -6),
                (36, 17),
                (13, 17),
                (-14, 22),
            ]
            self.safe = ramp(29 + 0.15 * y - x, 0, 9) * ramp(x + 36 + 0.35 * y, 0, 9)
        else:
            region = [
                (-83, 48),
                (-64, -4),
                (-29, -31),
                (-13, -36),
                (49, -29),
                (94, -20),
                (98, 4),
                (91, 24),
                (60, 21),
                (21, 10),
                (-21, 6),
                (-51, 19),
            ]
            self.safe = ramp(97 - x, 0, 9)
        skin = self.skin = np.full_like(self.paper, [245, 212, 179] if not far else [220, 184, 147])
        skin[:] -= (
            bell(x - (-20 if far else 75), 42) * ramp(y, -15, 60) * 46 + 7 * bell(y - 16, 26)
        )[..., None]
        self.mask = self.polygon(region, 2.6)
        self.delta = (np.minimum(0, self.paper / skin - 1) * self.mask[..., None]).astype("f")

    def draw(self, plate, lift, slope):
        x, y = self.x, self.y
        offset = lift + slope * (x / (-40 if self.far else 82))
        offset = np.clip(offset, -14, 21) * (0.75 if self.far else 1)
        v = y + offset
        moved = cv2.remap(self.delta, x + self.w / 2, v + self.h / 2, cv2.INTER_LINEAR)
        m = cv2.remap(self.mask, x + self.w / 2, v + self.h / 2, cv2.INTER_LINEAR)
        a = np.minimum(1, 2 * np.maximum(m, self.mask)) * self.safe
        pixels = (self.paper - self.delta * self.skin) * (1 + moved)
        self.place(plate, pixels, a)


class Eye(Patch):
    def __init__(self, plate, far):
        self.far = far
        super().__init__(plate, (639, 481) if far else (494, 441), 110 if far else 164, 116)
        self.register(plate)
        x, y = self.x, self.y
        if far:
            self.mask = self.polygon(
                [
                    (-31, -15),
                    (-31, -32),
                    (-14, -36),
                    (11, -30),
                    (24, -17),
                    (31, 13),
                    (18, 19),
                    (-18, 17),
                    (-27, 12),
                ],
                2.4,
            )
        else:
            self.mask = self.polygon(
                [
                    (-56, 3),
                    (-43, -23),
                    (-15, -40),
                    (18, -42),
                    (43, -28),
                    (53, -3),
                    (53, 12),
                    (34, 16),
                    (-32, 14),
                ],
                3.7,
            )
        self.mask *= ramp(y, -36, 11)

    def draw(self, plate, openness, gx, gy, tilt):
        f = self.far
        x, y = self.x, self.y
        u = (x + 4) / (27 if f else 48)
        dome = np.maximum(0, 1 - u * u)
        skin = np.full_like(self.paper, [249, 216, 179])
        skin -= ((31 if f else 8) + 15 * bell(y + 19, 16) + 17 * bell(u - (-1 if f else 1), 0.45))[
            ..., None
        ]
        bottom = (8 if f else 9) + u * (4 if f else 2) + dome * (openness * 5 - 5)
        top = (
            bottom
            - (16 if f else 22) * openness * dome**1.18
            - tilt * (0.85 if not f else -0.66) * u * dome * min(openness, 1)
        )
        crease = top - 6 - 15 * dome
        span = ramp(1 - abs(u), 0, 0.18)
        paint(skin, 0.33 * bell(y - crease, 3.2) * span, (75, 46, 31))
        paint(skin, 0.52 * bell(y - crease, 1.45) * span, (55, 33, 24))
        paint(skin, 0.32 * bell(y - top, 7) * span, (78, 44, 26))
        # Iris moves under the lids. The lids occlude the iris even in a wink.
        ball = np.full_like(skin, [255, 232, 202])
        dx = x + (12 if f else 14) - gx * (7 if f else 11)
        dy = y + 4 - gy * 7
        r = np.hypot(dx * (1.18 if f else 1), dy)
        paint(ball, ramp((16 if f else 20) - r, 0, 2), (46, 34, 24))
        paint(ball, 0.72 * bell(r - 13, 4) * ramp(dy, 2, 11), (127, 85, 52))
        paint(ball, ramp(10 - r, 0, 2), (32, 24, 20))
        paint(ball, 0.64 * bell(y - top, 8), (72, 44, 32))
        paint(ball, 0.94 * bell(np.hypot(dx + 1, dy + 1), 3.7), (255, 244, 215))
        paint(ball, 0.64 * bell(np.hypot(dx - 6, dy - 5), 1.9), (255, 231, 192))
        visible = ramp(y - top, 0, 2) * ramp(bottom - y, 0, 2) * span
        paint(skin, visible, ball)
        paint(skin, span * bell(y - bottom, 1.65) * 0.69, (87, 54, 37))
        paint(skin, span * bell(y - top, 4.4) * 0.97, (46, 30, 22))
        paint(skin, span * bell(y - top + 1, 2.35) * 0.98, (35, 25, 19))
        paint(skin, span * bell(y - top + 4, 1.2) * 0.5, (74, 52, 33))
        self.place(plate, skin, self.mask)


class Mouth(Patch):
    def __init__(self, plate):
        super().__init__(plate, (517, 609), 240, 202)
        self.register(plate)
        self.mask = self.polygon(
            [
                (-97, 1),
                (-91, -9),
                (-50, -14),
                (6, -20),
                (46, -19),
                (81, -11),
                (92, -1),
                (84, 26),
                (68, 49),
                (65, 72),
                (45, 84),
                (9, 83),
                (-30, 70),
                (-61, 51),
                (-89, 22),
            ],
            3.0,
        )
        x, y = self.x, self.y
        skin = np.full_like(self.paper, [255, 218, 183])
        skin -= (
            15 * bell(y - 26, 39)
            + 47 * bell(x - 84, 22)
            + 30 * bell(x + 87, 25)
            + 28 * bell(y + 8, 11)
        )[..., None]
        # Short descending strokes under the moustache.
        grain = np.sin(x * 0.72 + y * 0.37) + np.sin(x * 0.94 + y * 0.35)
        skin -= (bell(y + 14, 7) * (16 + 10 * grain))[..., None]
        self.skin = skin

    def draw(self, plate, smile, rest, slant, s):
        activity = s.get("activity", float(bool(s)))
        wide = s.get("wide", 0.5)
        roundness = s.get("round", 0) + (1 - activity) * min(0.72, rest) * max(
            0, 1 - 2 * abs(smile)
        )
        bite = s.get("bite", 0)
        tongue = s.get("tongue", 0)
        teeth = s.get("teeth", 0) * activity + (1 - activity) * min(1, rest * 3) * max(0, smile)
        jaw = min(1, s.get("open", 0) + rest * (1 - activity))
        height = jaw * (72 + 16 * roundness) + bite * 3
        x, y = self.x, self.y
        radius = 65 + 18 * (wide - 0.5) + 18 * max(0, smile) - 32 * roundness - 10 * bite
        radius = min(87, radius)
        u = (x - 4 * roundness) / radius
        edge = np.maximum(0, 1 - u * u)
        span = ramp(1 - abs(u), 0, 0.085)
        curve = 9 - 22 * smile * (1 - roundness) * u * u + slant * u * 10
        curve += (1 - roundness) * (1.5 * np.sin(5 * u + 0.3) * edge - 1.2 * bell(u + 0.08, 0.21))
        curve += roundness * 5 * u * u + 3 * bite * edge
        # The corners stay anchored while the lower lip opens. The tilted
        # lower bowl follows the perspective of the chin in the plate.
        v = u - 0.13 * jaw * edge
        top = curve - (3 + 9 * jaw) * edge + 0.6 * bell(u - 0.15, 0.2)
        bottom = top + height * np.maximum(0, 1 - v * v) ** (1.08 - 0.54 * roundness)
        mid = (top + bottom) * 0.5
        lip = self.skin.copy()
        # Warm reflected light and irregular pencil hatching on the corners.
        corner = bell(abs(x) - 74, 19) * bell(y - 16, 34)
        paint(lip, 0.22 * corner, (124, 74, 45))
        paint(lip, 0.13 * corner * bell(np.sin(0.44 * x + 0.18 * y), 0.53), (81, 51, 33))
        paint(lip, 0.29 * bell(y - top + 6, 6) * bell(u, 0.7), (185, 95, 75))
        paint(lip, 0.53 * bell(y - bottom - 10, 9) * span, (164, 89, 63))
        paint(lip, 0.65 * bell(y - bottom - 5, 4) * bell(u - 0.1, 0.50), (255, 228, 194))
        paint(lip, 0.45 * bell(y - bottom - 17, 2.4) * bell(u, 0.46), (135, 75, 51))
        paint(lip, 0.46 * span * bell(y - top + 4, 6), (90, 49, 32))
        # A puckered vowel compresses the folds on either side.
        ridge = abs(x - 4 * roundness) - radius + 3
        paint(lip, 0.35 * roundness * bell(ridge - 5, 9) * bell(y - 22, 15), (140, 81, 55))
        paint(
            lip,
            0.38 * roundness * bell(ridge - 10 + (y - 16) * 0.24, 2) * bell(y - 17, 10),
            (102, 61, 43),
        )
        # Mouth chamber, tongue, upper tooth arc and the lip biting the teeth.
        inner = np.full_like(lip, [49, 31, 24])
        inner += (17 * bell(y - mid, 15) * bell(u, 0.88))[..., None]
        ridge = bottom - height * (0.31 + 0.60 * tongue) * np.maximum(
            0, 1 - ((u + 0.06) / 0.77) ** 2
        )
        paint(inner, ramp(y - ridge, 0, 5), [167, 96, 72])
        paint(inner, 0.76 * bell(y - ridge - 13, 12) * ramp(y - ridge, 1, 4), (253, 193, 153))
        paint(inner, 0.5 * bell(y - ridge - 7, 6) * bell(u + 0.12, 0.08), (132, 74, 59))
        tx = u + 0.08 * u * u
        arc = tx * 10.2 - 1.2
        grooves = bell(np.sin(arc), 0.19)
        toothline = top + (4 + 21 * teeth + 6 * bite - 9 * tongue**3) * edge**0.43 - 2.1 * grooves
        enamel = np.full_like(lip, [255, 237, 210])
        enamel -= (12 + 54 * abs(u) ** 3 + 65 * bell(y - top, 5) + 27 * grooves)[..., None]
        paint(
            inner,
            ramp(toothline - y, 0, 2.4) * ramp(teeth, 0.12, 0.22) * ramp(0.91 - abs(u), 0, 0.1),
            enamel,
        )
        paint(lip, ramp(y - top, 0, 2) * ramp(bottom - y, 0, 2) * span, inner)
        paint(lip, span * bell(y - bottom, 2.3) * 0.79, (83, 45, 31))
        paint(lip, span * bell(y - top, 3.4) * 0.83, (44, 29, 21))
        paint(lip, span * bell(y - top, 1.6) * 0.86, (40, 27, 19))
        paint(lip, 0.85 * bell(abs(u) - 0.98, 0.083) * bell(y - curve, 6), (62, 34, 22))
        paint(
            lip,
            0.54 * bell(abs(x) - radius - 1 + (y - curve) * 0.29, 2.4) * bell(y - curve - 2, 9),
            (92, 54, 31),
        )
        # Stubble and shadow under the moving lower lip.
        shadow = (y - 36 - height * 0.67) - x * 0.10
        paint(lip, 0.37 * bell(shadow, 12) * bell(x, 47), (132, 82, 49))
        hairs = np.sin(x * 0.53 + y * 0.31) + np.sin(x * 0.93 + y * 0.57)
        paint(lip, 0.54 * bell(shadow, 11) * bell(x, 39) * ramp(hairs, 0, 1.5), (99, 67, 47))
        # Borrow actual chin hatching under closed poses.
        transfer = cv2.remap(
            self.paper,
            x + self.w / 2 + 6,
            y + self.h / 2 + 49 - height * 0.55,
            cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REPLICATE,
        )
        paint(lip, 0.48 * bell(x - 4, 45) * bell(shadow - 9, 14), transfer)
        self.place(plate, lip, self.mask)


class Face:
    def __init__(self, plate):
        self.plate = plate
        self.eyes = [Eye(plate, f) for f in (False, True)]
        self.brows = [Brow(plate, f) for f in (False, True)]
        self.mouth = Mouth(plate)

    def draw(self, pose, blink, gaze, speech):
        result = self.plate.copy()
        smile, rest, slant, lid, far_lid, lift, far_lift, tilt, far_tilt = pose.tolist()
        for i, (eye, brow) in enumerate(zip(self.eyes, self.brows)):
            eye.draw(
                result,
                (far_lid if i else lid) * (1 - blink),
                *gaze.tolist(),
                far_tilt if i else tilt
            )
            brow.draw(result, far_lift if i else lift, far_tilt if i else tilt)
        self.mouth.draw(result, smile, rest, slant, speech)
        return result
