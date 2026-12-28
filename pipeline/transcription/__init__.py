"""CPU transcription and mouth timing, always on the cleaned 16 kHz audio."""

import json
import os
import shutil
import subprocess
import wave
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from pipeline.audio import RATE


def _pcm(wav):
    with wave.open(str(wav), "rb") as f:
        if (f.getnchannels(), f.getsampwidth(), f.getframerate()) != (1, 2, RATE):
            raise ValueError("Expected a cleaned mono 16 kHz PCM16 WAV.")
        samples = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2")
    return samples.astype(np.float32) / 32768.0


@lru_cache(maxsize=1)
def _recognizer(model):
    from faster_whisper import WhisperModel
    from faster_whisper.utils import download_model

    if Path(model).is_dir():
        folder = Path(model)
    else:
        # Avoid even the usual version check on a warm cache. A partial download can
        # leave a snapshot directory with no weights, so verify the required files.
        try:
            folder = Path(download_model(model, local_files_only=True))
            if not all(
                (folder / name).is_file() for name in ("model.bin", "config.json", "tokenizer.json")
            ):
                raise FileNotFoundError("Incomplete model cache")
        except FileNotFoundError as exc:
            if os.getenv("HF_HUB_OFFLINE", "").lower() in {"1", "yes", "true", "on"}:
                raise RuntimeError(f"{model} is not installed. Connect once to download it.") from exc
            folder = Path(download_model(model))
    return WhisperModel(
        str(folder),
        device="cpu",
        compute_type="int8",
        cpu_threads=3,
        num_workers=1,
        local_files_only=True,
    )


def transcribe(wav: Path, model: str = "base.en") -> list[dict]:
    """Keep original words and punctuation. Model names ending in .en use English."""
    samples = _pcm(wav)
    segments, _ = _recognizer(model).transcribe(
        samples,
        language="en" if model.endswith(".en") else None,
        word_timestamps=True,
        vad_filter=True,
        beam_size=3,
        condition_on_previous_text=False,
        temperature=0.0,
    )
    duration = len(samples) / RATE
    words = []
    for segment in segments:
        for word in segment.words or []:
            text = word.word.strip()
            if not text:
                continue
            start = max(0.0, min(float(word.start), duration - 0.01))
            end = min(duration, max(float(word.end), start + 0.01))
            words.append({"text": text, "start": round(start, 4), "end": round(end, 4)})
    if not words:
        raise ValueError("No speech recognized. Try a clearer recording or a different model.")
    return words


def _amplitude(wav):
    """Fallback only. Estimate opening from energy, without phoneme recognition."""
    samples = _pcm(wav)
    cues = []
    step = RATE // 15
    for i in range(0, len(samples), step):
        window = samples[i : i + step]
        rms = np.sqrt(np.mean(window * window))
        value = "XBCD"[int(np.searchsorted([0.012, 0.045, 0.135], rms))]
        end = round((i + len(window)) / RATE, 4)
        if cues and cues[-1]["value"] == value:
            cues[-1]["end"] = end
        else:
            cues.append({"start": round(i / RATE, 4), "end": end, "value": value})
    return cues


def _binary():
    if os.getenv("RHUBARB"):
        return os.environ["RHUBARB"]
    local = Path(__file__).resolve().parents[2] / "tools" / "rhubarb"
    binary = local / ("rhubarb.exe" if os.name == "nt" else "rhubarb")
    return str(binary) if binary.is_file() else shutil.which("rhubarb")


def lips(wav: Path, words: list) -> tuple[list[dict], str]:
    """Fast phonetic timings by default. The optional English recognizer uses a dialog hint."""
    exe = _binary()
    if not exe:
        return _amplitude(wav), "amplitude (Rhubarb missing)"
    mode = os.getenv("RHUBARB_RECOGNIZER", "phonetic")
    if mode not in {"phonetic", "pocketSphinx"}:
        raise ValueError("RHUBARB_RECOGNIZER must be phonetic or pocketSphinx.")
    wav = Path(wav).resolve()
    try:
        with TemporaryDirectory(dir=wav.parent) as tmp:
            cmd = [exe, "-q", "--threads", "2", "-f", "json", "-r", mode]
            if mode == "pocketSphinx":
                script = Path(tmp) / "dialog.txt"
                script.write_text(" ".join(w["text"] for w in words), encoding="utf-8")
                cmd += ["-d", str(script)]
            cmd.append(str(wav))
            proc = subprocess.run(cmd, check=True, capture_output=True, timeout=600)
            cues = json.loads(proc.stdout)["mouthCues"]
            if not cues or not any(c["value"] != "X" for c in cues):
                raise ValueError("No mouth movement")
            return cues, "rhubarb"
    except (OSError, subprocess.SubprocessError, KeyError, ValueError) as exc:
        return _amplitude(wav), f"amplitude (Rhubarb failed, {type(exc).__name__})"
