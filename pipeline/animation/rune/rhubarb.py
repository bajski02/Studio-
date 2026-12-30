"""Rhubarb-backed mouth motion on the uncut, dry voice timeline."""
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from .speech import _energy

SHAPES = "XABCDEFGH"


def validate(rows):
    if not rows or all(x["value"] == "X" for x in rows):
        raise ValueError("Rhubarb found no speech")
    end = 0
    for row in rows:
        a, b = float(row["start"]), float(row["end"])
        if not (end - 1e-5 <= a < b and row["value"] in tuple(SHAPES)):
            raise ValueError(f"Invalid Rhubarb cue {row!r}")
        end = b
    return rows


def recognize(job, pcm, words):
    """Keep the machine analysis separate from any editorial corrections."""
    from pipeline.transcription import _binary
    import wave

    binary = _binary()
    if not binary:
        raise RuntimeError("Install Rhubarb or point RHUBARB to its executable.")
    mode = os.environ.get("RHUBARB_RECOGNIZER", "pocketSphinx")
    if mode not in ("phonetic", "pocketSphinx"):
        raise ValueError("Unrecognized Rhubarb recognizer")
    text = " ".join(w["text"] for w in words).strip()
    audio = np.asarray(pcm, dtype="<i2").tobytes()
    # Cache only against the exact speech signal, transcript and recognizer.
    target = Path(job) / "rhubarb"
    target.mkdir(exist_ok=True)
    result = target / (mode + ".json")
    source, script = target / (mode + ".wav"), target / (mode + ".txt")
    if result.exists() and script.exists() and source.exists() and script.read_text(encoding="utf-8") == text:
        with wave.open(str(source), "rb") as f:
            if f.readframes(f.getnframes()) == audio:
                return validate(json.loads(result.read_text())["mouthCues"])
    with TemporaryDirectory(dir=target) as directory:
        folder = Path(directory)
        speech, dialog = folder / "speech.wav", folder / "dialog.txt"
        with wave.open(str(speech), "wb") as f:
            f.setparams((1, 2, 16000, 0, "NONE", ""))
            f.writeframes(audio)
        dialog.write_text(text, encoding="utf-8")
        cmd = [binary, "-q", "--threads", "3", "-r", mode, "--extendedShapes", "GHX", "-f", "json"]
        if mode == "pocketSphinx" and text:
            cmd.extend(["-d", str(dialog)])
        data = subprocess.check_output(cmd + [str(speech)], timeout=600)
        rows = validate(json.loads(data)["mouthCues"])
        result.unlink(missing_ok=True)
        speech.replace(source)
        dialog.replace(script)
        result.write_bytes(data)
        return rows


def correct(rows, overrides):
    """Local pickups replace only the specified interval, keeping all other cues."""
    for start, end, value in overrides:
        out = []
        for row in rows:
            if row["end"] <= start or row["start"] >= end:
                out.append(row)
            else:
                if row["start"] < start:
                    out.append(dict(row, end=start))
                if row["end"] > end:
                    out.append(dict(row, start=end))
        out.append(dict(start=start, end=end, value=value))
        rows = sorted(out, key=lambda item: item["start"])
    return validate(rows)


class RhubarbTrack:
    """Keep phoneme holds readable and blend into the next ink contour before the sound."""

    def __init__(self, cues, samples):
        self.rows = validate(cues)
        self.drive, self.gate = _energy(samples)

    def at(self, t):
        # Each key gets a hold. Short contacts never disappear into an average.
        lead = t + .026
        weights = {key: 0.0 for key in SHAPES}
        previous = "X"
        prev_len = 1.
        for row in self.rows:
            a, b, code = row["start"], row["end"], row["value"]
            half = min(.053, .46 * (b-a), .46 * prev_len)
            if lead < a - half:
                weights[previous] = 1.
                break
            if lead < a + half:
                u = (lead-a+half)/(2*half)
                blend = u*u*(3-2*u)
                weights[previous] = 1-blend
                weights[code] += blend
                break
            previous, prev_len = code, b-a
        else:
            weights[previous if lead < self.rows[-1]["end"] else "X"] = 1.
        i = min(len(self.drive)-1, max(0, round(lead*200)))
        # The recording modulates intensity only. It cannot invent a vowel.
        gate = float(self.gate[i])
        for key in SHAPES[1:]:
            weights[key] *= gate
        weights["X"] = 1-sum(weights[key] for key in SHAPES[1:])
        return dict(weights=weights, energy=float(self.drive[i]))
