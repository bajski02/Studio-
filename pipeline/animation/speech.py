"""Continuous voice envelope and local, antialiased lower-face articulation."""

import numpy as np
from PIL import Image


def track(samples, words):
    a = samples[: len(samples) // 160 * 160].reshape(-1, 160) / 32768.0
    times = np.arange(len(a)) * 0.01
    power = np.sqrt((a * a).mean(axis=1))
    pressure = np.clip((20 * np.log10(power + 1e-6) + 38) / 25, 0, 1) ** 1.5
    rounding = times * 0
    for w in words:
        start, end = w["start"], w["end"]
        s = w["text"].lower().strip(".,?")
        if s.startswith(("m", "b", "p")):
            pressure *= 1 - 0.99 * np.exp(-(((times - start + 0.012) / 0.054) ** 2))
        if s.endswith(("m", "p", "b")):
            pressure *= 1 - 0.98 * np.exp(-(((times - end + 0.025) / 0.054) ** 2))
        if s in (
            "who",
            "bro",
            "to",
            "do",
            "use",
            "would",
            "our",
            "clothes",
            "threw",
            "looked",
            "could",
            "out",
            "so",
            "home",
        ):
            rounding[(times >= start) & (times <= end)] = 1

    def smooth(v, width):
        k = np.exp(-((np.arange(-18, 19) / width) ** 2))
        return np.convolve(v, k / k.sum(), "same")

    return np.stack((smooth(pressure, 4.6), smooth(rounding, 7.5)), axis=1)


Y, X = np.mgrid[0:64:0.5, 0:88:0.5]


def articulate(head, cue):
    level, rounding = cue
    if level < 0.025:
        return
    left, top = 72, 125
    crop = head.crop((left, top, left + 88, top + 64))
    a = np.asarray(crop).astype("f")
    x = X - 46
    seam = 21.35 + 0.064 * x + 0.003 * x * x
    width = 16 - 6 * rounding
    height = level * (8 + 1.2 * rounding)
    aperture = height * np.clip(1 - (x / width) ** 2, 0, 1) ** 0.82
    dy = Y - seam
    jaw = height * 0.56 * np.exp(-((x / 39) ** 4)) * np.clip((64 - Y) / 9, 0, 1)
    fall = np.clip((dy - aperture) / 23, 0, 1)
    srcY = Y - np.where(dy > 0, aperture * (1 - fall) + jaw * fall, 0)
    srcX = X + x * 0.23 * rounding * level * np.exp(-((x / 19) ** 2 + (dy / 12) ** 2))

    def axis(s, n):
        s = np.clip(s, 0, n - 1.001)
        i = s.astype(int)
        return i, (s - i)[..., None]

    y, v = axis(srcY, 64)
    xx, u = axis(srcX, 88)
    pix = (a[y, xx] * (1 - u) + a[y, xx + 1] * u) * (1 - v) + (
        a[y + 1, xx] * (1 - u) + a[y + 1, xx + 1] * u
    ) * v
    interior = (dy >= 0) & (dy < aperture)
    pix[interior, :3] = [49, 31, 28]
    pix[interior & (dy > aperture * 0.68) & (aperture > 3), :3] = [116, 65, 54]
    teeth = (
        interior
        & (dy < np.minimum(aperture * 0.34, 1.7))
        & (aperture > 2.1)
        & (dy > 0.1)
    )
    pix[teeth, :3] = [201, 177, 147]
    head.paste(
        Image.fromarray(np.uint8(pix)).resize(crop.size, Image.Resampling.LANCZOS),
        (left, top),
    )
