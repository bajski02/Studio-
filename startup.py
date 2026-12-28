"""First-run installer and launcher. Invoked by Start Studio.cmd inside .venv."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REQUIREMENTS = ROOT / "requirements.txt"
READY = ROOT / ".venv" / ".studio-ready"
RHUBARB_DIR = ROOT / "tools" / "rhubarb"
RELEASE = "Rhubarb-Lip-Sync-1.14.0-Windows"
URL = f"https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.14.0/{RELEASE}.zip"
SHA256 = "62fa416a8d5e382a3828ee4bef358ce520d0b4cabdeaea75a7ac266d098d1fe3"


def extract_rhubarb(archive: Path, target: Path) -> None:
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA256:
            raise RuntimeError("Rhubarb download failed verification. Reconnect and run setup again.")
    # Only the runtime and license belong in tools. Exclude demo assets and test recordings.
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            name = info.filename.removeprefix(RELEASE + "/")
            if info.is_dir() or not (name.startswith("res/") or name in ("rhubarb.exe", "LICENSE.md")):
                continue
            dest = target / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as source, dest.open("wb") as out:
                shutil.copyfileobj(source, out)
    if not (target / "res/sphinx/en-us.lm.bin").is_file() or not (target / "rhubarb.exe").is_file():
        raise RuntimeError("Incomplete Rhubarb installation.")


def install_rhubarb() -> None:
    print("[2/4] Downloading Rhubarb Lip Sync 1.14.0 from GitHub (87 MB)...")
    RHUBARB_DIR.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=RHUBARB_DIR.parent) as temp:
        archive = Path(temp) / "rhubarb.zip"
        with urllib.request.urlopen(URL, timeout=90) as source, archive.open("wb") as out:
            shutil.copyfileobj(source, out)
        extract_rhubarb(archive, Path(temp) / "runtime")
        shutil.copytree(Path(temp) / "runtime", RHUBARB_DIR, dirs_exist_ok=True)


def ffmpeg_path() -> str:
    if os.environ.get("FFMPEG"):
        return os.environ["FFMPEG"]
    from imageio_ffmpeg import get_ffmpeg_exe

    return get_ffmpeg_exe()


def check_media(ffmpeg: str, rhubarb: str) -> None:
    print("[3/4] Checking lip sync and encoding a temporary video...")
    subprocess.run([rhubarb, "--version"], check=True, timeout=15)
    with tempfile.TemporaryDirectory() as temp:
        test = Path(temp) / "test.mp4"
        subprocess.run(
            [
                ffmpeg,
                "-nostdin",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=s=90x160:r=30",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=16000:cl=mono",
                "-t",
                "0.3",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                str(test),
            ],
            check=True,
            timeout=30,
        )
        subprocess.run(
            [ffmpeg, "-nostdin", "-v", "error", "-xerror", "-i", str(test), "-f", "null", "-"],
            check=True,
            timeout=30,
        )


def check_speech() -> None:
    print("[4/4] Loading the English speech model (first download about 150 MB)...")
    try:
        import numpy as np

        from pipeline.transcription import _recognizer

        engine = _recognizer("base.en")
    except (ImportError, OSError):
        print("If Windows reports a missing DLL, install https://aka.ms/vc14/vc_redist.x64.exe")
        raise
    segments, _ = engine.transcribe(np.zeros(16000, dtype=np.float32), language="en", beam_size=1)
    list(segments)  # The engine defers inference until iteration.


def main(setup_only: bool) -> int:
    if (
        sys.prefix == sys.base_prefix
        or sys.version_info[:2] not in {(3, 11), (3, 12)}
        or sys.maxsize < 2**32
    ):
        raise RuntimeError("Use Start Studio.cmd with a 64-bit Python 3.11 or 3.12 environment.")
    os.chdir(ROOT)
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    fingerprint = hashlib.sha256(REQUIREMENTS.read_bytes() + Path(__file__).read_bytes()).hexdigest()
    rhubarb = os.environ.get("RHUBARB") or str(RHUBARB_DIR / "rhubarb.exe")
    if setup_only or not READY.is_file() or READY.read_text() != fingerprint or not shutil.which(rhubarb):
        READY.unlink(missing_ok=True)
        print("[1/4] Installing project packages in .venv...")
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "--only-binary=:all:",
                "-r",
                str(REQUIREMENTS),
            ],
            check=True,
        )
        if not os.environ.get("RHUBARB"):
            install_rhubarb()
        check_media(ffmpeg_path(), rhubarb)
        check_speech()
        READY.write_text(fingerprint)
        print("Setup complete. Open Start Studio.cmd any time.")
    if setup_only:
        return 0
    os.environ.update(FFMPEG=ffmpeg_path(), RHUBARB=rhubarb)
    print("Opening AI Content Studio. Keep this window open while working.")
    return subprocess.call([sys.executable, "-m", "app.server"])


if __name__ == "__main__":
    try:
        raise SystemExit(main("--setup" in sys.argv))
    except KeyboardInterrupt:
        raise SystemExit(0)
    except Exception as exc:
        print(f"Studio could not start: {exc}")
        print("Check your connection and run Setup Studio.cmd. See docs/WINDOWS.md for fixes.")
        raise SystemExit(1)
