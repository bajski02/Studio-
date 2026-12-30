from pathlib import Path
import numpy as np
import subprocess
import wave

R = 48000


def read(path):
    return np.frombuffer(
        subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(path),
                "-ar",
                str(R),
                "-ac",
                "1",
                "-f",
                "f32le",
                "-",
            ]
        ),
        dtype="<f4",
    ).copy()


def unit(a):
    return a / (1e-6 + np.abs(a).max())


def mix(job, times, bed_level=0.052, dialogue_gain=1.0):
    v = read(job / "voice.wav")

    def stem(name):
        src = job / (name + ".wav")
        if not src.is_file():
            src = (
                Path(__file__).resolve().parents[1]
                / "assets"
                / "audio"
                / "dryer"
                / (name + ".opus")
            )
        return read(src)

    music = stem("music")
    fx = stem("foley")
    track = np.zeros_like(v)

    def hit(time, start, end, gain, speed=1):
        x = fx[int(start * R) : int(end * R)]
        x = unit(np.interp(np.arange(0, len(x), speed), np.arange(len(x)), x)) * gain
        length = min(len(x) // 3, 700)
        x[:length] *= np.linspace(0, 1, length)
        x[-length:] *= np.linspace(1, 0, length)
        j = round(time * R)
        track[j : j + len(x)] += x[: len(track) - j]

    for t in [3.64, 14.98, 24.76, 30.33, 44.17]:
        hit(t, 0.09, 0.68, 0.124, 1.22)
    for t in [7.21, 12.55, 17.22, 21.24, 29.31, 32.46, 38.48]:
        hit(t, 2.14, 2.82, 0.19, 1.15)
    for i, t in enumerate([22.45, 23.05, 23.85]):
        hit(t - 0.14, 2.15, 2.77, 0.39, 1.12 + i * 0.21)
    for t in [10.99, 19.81, 27.38, 45.89]:
        hit(t, 10, 11.7, 0.17, 1.13)
    for t in [21, 27.8, 37.44]:
        hit(t, 4.03, 4.61, 0.29)
    hit(21.33, 6, 9.55, 0.086, 0.70)
    hit(17.08, 6, 9.55, 0.075, 1.5)
    out = []
    m = 0
    for a, b in times:
        n = round((b - a) * 30) * 1600
        j = round(a * R)
        t = a + np.arange(n) / R
        duck = np.interp(
            t,
            [3.63, 3.72, 30.7, 31.14, 34.47, 34.56, 37.39, 37.55, 47.38, 48],
            [0.5, 1, 1, 0.18, 0.18, 0, 0, 1, 1, 0],
        )
        bed = music[m : m + n]
        bed = bed * bed_level / (np.std(music) + 1e-6) * duck
        y = (v[j : j + n] * dialogue_gain + track[j : j + n]) * 0.91
        if a > 41:
            y[: int(0.012 * R)] *= 0
        y[:480] *= np.linspace(0, 1, 480)
        y[-480:] *= np.linspace(1, 0, 480)
        out.append(y + bed)
        m += n
    x = np.concatenate(out)
    with wave.open(str(job / "mix2.wav"), "wb") as w:
        w.setparams((1, 2, R, 0, "NONE", ""))
        w.writeframes((np.clip(x, -0.94, 0.94) * 32767).astype("<i2").tobytes())
