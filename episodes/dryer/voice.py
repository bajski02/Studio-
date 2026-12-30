"""This take only. Run with the original Recording.m4a and the new job directory."""

import sys, subprocess
from pathlib import Path
import numpy as np
from scipy import signal, ndimage
from scipy.io import wavfile

R = 48000


def master(src, dest):
    eq = "aformat=channel_layouts=mono,adeclick=t=2.8:w=38:o=75,highpass=f=72,equalizer=f=185:t=q:w=.84:g=2.8,equalizer=f=485:t=q:w=1.15:g=-1.45,equalizer=f=3200:t=q:w=1.2:g=1.2,lowpass=f=15000"
    v = np.frombuffer(
        subprocess.check_output(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-i",
                str(src),
                "-af",
                eq,
                "-ar",
                str(R),
                "-f",
                "f32le",
                "-",
            ]
        ),
        "<f4",
    ).astype(float)
    t = np.arange(len(v)) / R
    # Taper recorded lip clicks, inhalations and key taps at the actual gaps.
    for a, b, g in [
        (0, 3.754, 0),
        (4.611, 4.803, 0.038),
        (5.994, 6.538, 0.045),
        (7.647, 7.801, 0.068),
        (8.995, 10.27, 0.02),
        (10.714, 11.132, 0.021),
        (13.78, 14.01, 0.16),
        (14.566, 15.074, 0.11),
        (16.32, 16.39, 0.25),
        (18.067, 18.177, 0.18),
        (20.57, 21.087, 0.105),
        (22.3, 22.421, 0.055),
        (23.61, 23.81, 0.3),
        (24.45, 24.815, 0.07),
        (26.013, 26.403, 0.017),
        (27.46, 27.73, 0.08),
        (28.79, 29.201, 0.07),
        (31.006, 31.802, 0.06),
        (32.25, 32.34, 0.22),
        (33.46, 34.4, 0.012),
        (34.723, 35.153, 0.035),
        (37.166, 37.51, 0.016),
        (38.249, 38.454, 0.1),
        (40.733, 42.124, 0),
        (45.55, 45.844, 0.135),
        (47.9, 49, 0),
    ]:
        start = max(0, int((a - 0.028) * R))
        end = int((b + 0.023) * R)
        v[start:end] *= np.interp(t[start:end], [a - 0.028, a, b, b + 0.023], [1, g, g, 1])

    def level(x, ms):
        # Short RMS measurements at 1ms intervals with smooth interpolation.
        frames = np.pad(x, (0, (-len(x)) % 48)).reshape(-1, 48)
        z = ndimage.gaussian_filter1d(np.mean(frames**2, 1), ms)
        return np.interp(t * 1000, np.arange(len(z)) + 0.5, 10 * np.log10(z + 1e-11))

    hi = signal.sosfiltfilt(signal.butter(2, 4900, "highpass", fs=R, output="sos"), v)
    ess = level(hi, 9)
    cut = np.clip((ess + 52) * 0.38, 0, 5.2) * np.clip((ess - level(v, 9) + 15) / 10, 0, 1)
    v += hi * (10 ** (-cut / 20) - 1)
    rms = level(v, 54)
    gain = (
        18 + np.clip((-34 - rms) * 0.54, -10, 3.9) - np.clip((-50 - level(v, 11)) * 0.69, 0, 13)
    )
    v *= 10 ** (gain / 20)
    peak = ndimage.maximum_filter1d(np.abs(v), size=1200)[::48]
    att = ndimage.gaussian_filter1d(np.maximum(1, peak / 0.66), 5)
    v /= np.interp(t * 1000, np.arange(len(att)), att)
    wavfile.write(dest / "voice.wav", R, (np.clip(v, -0.81, 0.81) * 32767).astype("<i2"))


if __name__ == "__main__":
    master(Path(sys.argv[1]), Path(sys.argv[2]))
