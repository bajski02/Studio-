"""Local narration cleanup. The resulting PCM file is the single timeline for every stage."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import wave

import numpy as np

RATE = 16000
_FRAME = RATE // 50  # 20 ms
_QUIET = 32768 * 10 ** (-48 / 20)


def _speech_ranges(wav):
    """Keep short pauses intact. For gaps over 1.4 s, retain 240 ms at each edge."""
    start = last = None
    pos = 0
    while block := wav.readframes(_FRAME):
        samples = np.frombuffer(block, dtype="<i2").astype(np.float32)
        if samples.dot(samples) > _QUIET ** 2 * len(samples):
            if start is None:
                start = max(0, pos - 6 * _FRAME)
            elif pos - last > 70 * _FRAME:
                yield start, last + 12 * _FRAME
                start = pos - 12 * _FRAME
            last = pos + len(samples)
        pos += len(samples)
    if start is None:
        raise ValueError("No audible narration. Check your microphone and record again.")
    yield start, min(pos, last + 10 * _FRAME)


def clean(source: Path, dest: Path, max_seconds: int = 0) -> float:
    """Decode, remove rumble, target −16 LUFS, shorten silence and optionally cap duration."""
    source, dest = Path(source).resolve(), Path(dest).resolve()
    if source == dest or max_seconds < 0:
        raise ValueError("Use a separate output file and a nonnegative duration.")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        raw, ready = Path(tmp) / "normalized.wav", Path(tmp) / "voice.wav"
        cmd = [
            os.getenv("FFMPEG", "ffmpeg"), "-v", "error", "-nostdin",
            "-protocol_whitelist", "file,pipe", "-i", str(source), "-map", "0:a:0",
            "-map_metadata", "-1", "-af",
            "aformat=channel_layouts=mono,highpass=f=65,loudnorm=I=-16:TP=-1.5:LRA=12",
            "-ac", "1", "-ar", str(RATE), "-c:a", "pcm_s16le", str(raw),
        ]
        proc = subprocess.run(cmd, capture_output=True, timeout=600)
        if proc.returncode:
            reason = proc.stderr.decode(errors="replace").strip()[-400:]
            raise ValueError(f"FFmpeg could not decode this recording. {reason}")
        with wave.open(str(raw), "rb") as wav:
            ranges = list(_speech_ranges(wav))
            limit = int(max_seconds * RATE) if max_seconds else wav.getnframes()
            written = 0
            with wave.open(str(ready), "wb") as out:
                out.setparams(wav.getparams())
                for start, end in ranges:
                    wav.setpos(start)
                    left = min(end - start, limit - written)
                    while left:
                        n = min(left, RATE)
                        out.writeframesraw(wav.readframes(n))
                        written += n
                        left -= n
                    if written >= limit:
                        break
        ready.replace(dest)
    return written / RATE
