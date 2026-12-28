"""Local narration cleanup. The resulting PCM file is the single timeline for every stage."""

import os
import subprocess
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

RATE = 16000
_QUIET = 32768 * 10 ** (-48 / 20)


def _speech_ranges(wav):
    frame = wav.getframerate() // 50
    # Keep short pauses intact. For gaps over 1.4 s, retain 240 ms at each edge.
    start = last = None
    pos = 0
    while block := wav.readframes(frame):
        samples = np.frombuffer(block, dtype="<i2").astype(np.float32)
        if samples.dot(samples) > _QUIET**2 * len(samples):
            if start is None:
                start = max(0, pos - 6 * frame)
            elif pos - last > 70 * frame:
                yield start, last + 12 * frame
                start = pos - 12 * frame
            last = pos + len(samples)
        pos += len(samples)
    if start is None:
        raise ValueError("No audible narration. Check your microphone and record again.")
    yield start, min(pos, last + 10 * frame)


def clean(source: Path, dest: Path, max_seconds: int = 0, master: Path | None = None) -> float:
    """Decode, remove rumble, target −16 LUFS, shorten silence and optionally cap duration."""
    source, dest = Path(source).resolve(), Path(dest).resolve()
    rate = RATE
    if master is not None:
        master = Path(master).resolve()
        if master in (source, dest):
            raise ValueError("Keep the voice master separate from the source and analysis file.")
    if source == dest or max_seconds < 0:
        raise ValueError("Use a separate output file and a nonnegative duration.")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        raw, ready = Path(tmp) / "normalized.wav", Path(tmp) / "voice.wav"
        cmd = [
            os.getenv("FFMPEG", "ffmpeg"),
            "-v",
            "error",
            "-nostdin",
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(source),
            "-filter_complex",
            "[0:a:0]aformat=channel_layouts=mono,highpass=f=65,loudnorm=I=-16:TP=-1.5:LRA=12"
            + (",asplit=2[analysis][master]" if master is not None else "[analysis]"),
            "-map",
            "[analysis]",
            "-map_metadata",
            "-1",
            "-ac",
            "1",
            "-ar",
            str(rate),
            "-c:a",
            "pcm_s16le",
            str(raw),
        ]
        full = Path(tmp) / "full.wav"
        if master is not None:
            cmd += [
                "-map",
                "[master]",
                "-map_metadata",
                "-1",
                "-ac",
                "1",
                "-ar",
                "48000",
                "-c:a",
                "pcm_s16le",
                str(full),
            ]
        proc = subprocess.run(cmd, capture_output=True, timeout=600)
        if proc.returncode:
            reason = proc.stderr.decode(errors="replace").strip()[-400:]
            raise ValueError(f"FFmpeg could not decode this recording. {reason}")
        with wave.open(str(raw), "rb") as wav:
            ranges = list(_speech_ranges(wav))
            limit = int(max_seconds * rate) if max_seconds else wav.getnframes()

        # Apply identical cuts to the two independent resampling paths.
        def trim(src, outpath, factor):
            written = 0
            with wave.open(str(src), "rb") as wav, wave.open(str(outpath), "wb") as out:
                out.setparams(wav.getparams())
                for start, end in ranges:
                    wav.setpos(min(start * factor, wav.getnframes()))
                    left = min((end - start) * factor, limit * factor - written)
                    while left > 0:
                        n = min(left, rate * factor)
                        out.writeframesraw(wav.readframes(n))
                        written += n
                        left -= n
                    if written >= limit * factor:
                        break
            return written

        written = trim(raw, ready, 1)
        if master is not None:
            cut = Path(tmp) / "cut.wav"
            trim(full, cut, 3)
            cut.replace(master)
        ready.replace(dest)
    return written / rate
