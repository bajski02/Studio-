"""Subframe speech controls for the pencil character.

Construct once on the *clean narration* clock, then sample in any order. All
durations are seconds. Rhubarb drives lip shape, voice power refines the jaw,
and a separate contact envelope seals bilabials even between loud vowels.
"""

import numpy as np

_HZ = 200  # control points per second, independent of the output frame rate
_KEYS = ("open", "wide", "round", "teeth", "tongue", "bite", "activity")
# Rest width is .5. The mouth painter owns expression and actual pixel sizes.
_POSE = {
    "X": (0, 0.50, 0, 0, 0, 0, 0),  # quiet
    "A": (0, 0.47, 0, 0, 0, 0, 1),  # m, b, p
    "B": (0.17, 0.73, 0, 0.90, 0.03, 0, 1),  # consonants, clenched teeth
    "C": (0.53, 0.83, 0.02, 0.78, 0.17, 0, 1),
    "D": (0.97, 0.64, 0.05, 0.62, 0.38, 0, 1),
    "E": (0.63, 0.32, 0.75, 0.28, 0.15, 0, 1),
    "F": (0.28, 0.14, 1, 0.04, 0, 0, 1),  # pursed
    "G": (0.16, 0.60, 0, 0.92, 0, 1, 1),  # f, v
    "H": (0.40, 0.66, 0.06, 0.68, 1, 0, 1),  # l
}
_REST = np.array(_POSE["X"])


def _smooth(v, seconds):
    radius = round(seconds * _HZ * 3)
    k = np.arange(-radius, radius + 1) / (seconds * _HZ)
    weights = np.exp(-0.5 * k**2)
    padded = np.pad(v, radius, mode="edge")
    return np.convolve(padded, weights / weights.sum(), mode="valid")


def _energy(samples):
    """One gently varying jaw driver and a slower breath/noise gate."""
    a = np.asarray(samples, dtype=np.float32)
    if a.ndim != 1:
        raise ValueError("Expected mono 16 kHz samples")
    step = 16000 // _HZ
    blocks = np.pad(a, (0, -a.size % step)).reshape(-1, step)
    rms = np.sqrt(np.mean(blocks**2, axis=1))
    # Keep a single click, the waveform period and individual consonant spikes
    # out of the animation. A median of five blocks spans 25 ms.
    rms = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(rms, 2), 5), axis=1)
    db = 20 * np.log10(1e-7 + rms)
    peak = np.clip(np.percentile(db, 97), -22, -5)
    drive = _smooth(np.clip((db - peak + 26) / 26, 0, 1), 0.023)
    gate = _smooth(np.clip((db - peak + 35) / 14, 0, 1), 0.039)
    return drive, np.clip(gate * 1.65 - 0.10, 0, 1)


def _frames(rows, count):
    for row in rows:
        a = max(0, round(float(row["start"]) * _HZ))
        b = min(count, round(float(row["end"]) * _HZ))
        if a < b:
            yield a, b, row


def _contact(limits, a, b):
    """Keep a brief flat closure, with an eased approach and release."""
    hold = min(6, (b - a - 8) // 2)
    left, right = max(0, a + hold), min(len(limits) - 1, b - hold)
    span = 27
    start, end = max(0, left - span), min(len(limits), right + span)
    t = np.arange(start, end)
    distance = np.maximum(left - t, t - right)
    u = np.clip(distance / span, 0, 1)
    limits[start:end] = np.minimum(limits[start:end], u * u * (3 - 2 * u))


class SpeechTrack:
    """Use Rhubarb or Studio X/B/C/D fallback cues and optional float PCM."""

    def __init__(self, cues, samples=None, words=None):
        cues = list(cues or ())
        words = list(words or ())
        has_pcm = samples is not None and len(samples) > 0
        seconds = max((float(row["end"]) for row in cues + words), default=0.0)
        if has_pcm:
            seconds = max(seconds, len(samples) / 16000)
        n = int(np.ceil(seconds * _HZ)) + 1
        raw = np.tile(_REST, (n, 1))
        limits = np.ones(n)
        consonant = np.zeros(n)
        if has_pcm:
            drive, gate = _energy(samples)
            drive = np.pad(drive, (0, n - len(drive)))
            gate = np.pad(gate, (0, n - len(gate)))
        if not cues and has_pcm:
            raw[:] = _POSE["C"]
            raw[:, 0] = 0.12 + 0.72 * drive
        for a, b, row in _frames(cues, n):
            code = row["value"]
            raw[a:b] = _POSE.get(code, _REST)
            if code == "A":
                _contact(limits, a, b)
            elif code == "B":
                consonant[a:b] = 1

        if words:
            # Timestamps reject off-script noises and fill missed lip closures.
            # Overlap the first frames of a labial onset with the recognized
            # contact. This prevents a brief open gap before the actual release.
            voiced = np.zeros(n)
            for a, b, row in _frames(words, n):
                voiced[max(0, a - 14) : b + 14] = 1
                word = row["text"].lower().strip(" .,!?;:'’\"-")
                if word.startswith(("b", "m", "p")) and not word.startswith(("ph", "ps")):
                    _contact(limits, max(0, a - 10), a + 7)
                if word.endswith(("m", "p", "b")):
                    _contact(limits, b - 14, b + 3)
            raw[voiced == 0] = _REST
            consonant *= voiced

        if has_pcm:
            # B often spans an entire syllable. Let vowel energy under that
            # cue open the jaw without switching teeth or tongue abruptly.
            raw[:, 0] *= 0.43 + 0.62 * drive
            raw[:, 0] += 0.35 * drive**2 * consonant
            raw[:, 0] *= gate
            raw[:, 6] *= gate
            for col in (1, 2, 3, 4, 5):
                raw[:, col] = _REST[col] + gate * (raw[:, col] - _REST[col])
        # Smooth each articulator at its own speed. Padding with the resting
        # pose also handles very short clips and out-of-order scene retakes.
        pad = 36
        padded = np.vstack((np.tile(_REST, (pad, 1)), raw, np.tile(_REST, (pad, 1))))
        for col, sigma in enumerate((0.043, 0.042, 0.042, 0.043, 0.042, 0.042, 0.058)):
            raw[:, col] = _smooth(padded[:, col], sigma)[pad:-pad]
        # Rhubarb and transcription often mark the same contact a frame
        # or two apart. Bridge duplicate contacts to avoid flashing teeth.
        seals = np.flatnonzero(limits == 0)
        for i in np.flatnonzero((np.diff(seals) > 1) & (np.diff(seals) <= 14)):
            limits[seals[i] : seals[i + 1]] = 0
        # A rounded minimum eases into the closure without a kink where
        # the jaw and lip paths intersect. A closed lip always wins.
        aperture = _smooth(np.minimum(raw[:, 0], limits), 0.023)
        denom = aperture**3 + limits**3 - (aperture * limits) ** 3
        raw[:, 0] = aperture * limits / np.cbrt(np.maximum(1e-16, denom))
        raw[:, 3:6] *= limits[:, None]
        # Hold expression through syllable gaps. A zero waveform must remain
        # completely at rest even if the recognizer hallucinated a consonant.
        active = np.maximum(raw[:, 6], (1 - limits) * (raw[:, 6] > 0.065))
        held = np.lib.stride_tricks.sliding_window_view(np.pad(active, 16), 33).max(axis=1)
        raw[:, 6] = np.clip(_smooth(held, 0.061) * 1.12, 0, 1)
        self._values = np.clip(raw, 0, 1)

    def at(self, t):
        """Return a fresh dict of normalized controls on the recording clock."""
        frame = float(t) * _HZ
        if not 0 <= frame < len(self._values) - 1:
            return dict(zip(_KEYS, _POSE["X"]))
        i = int(frame)
        a, b = self._values[i : i + 2]
        return dict(zip(_KEYS, (a + (b - a) * (frame - i)).tolist()))
