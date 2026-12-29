"""Render a reusable shot to a transparent MOV. Optional narration uses Studio Rhubarb."""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FF = os.getenv("FFMPEG", "ffmpeg")


def run():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cue", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--voice", type=Path)
    args = p.parse_args()
    opts = json.loads(args.cue.read_text(encoding="utf-8"))
    width, height, fps = (
        opts.get(k, v) for k, v in zip(["width", "height", "fps"], [1080, 1920, 60])
    )
    if args.output.suffix.lower() != ".mov":
        p.error("Choose a .mov output for ProRes 4444.")
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        command = [
            FF,
            "-v",
            "error",
            "-n",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgba",
            "-video_size",
            f"{width}x{height}",
            "-framerate",
            str(fps),
            "-i",
            "-",
        ]
        if args.voice:
            exe = (
                os.getenv("RHUBARB")
                or shutil.which("rhubarb")
                or str(ROOT.parent / "tools" / "rhubarb" / "rhubarb.exe")
            )
            wav, pcm, lips = (
                folder / x for x in ("voice.wav", "voice.pcm", "lips.json")
            )
            subprocess.run(
                [FF, "-v", "error", "-i", args.voice, "-ar", "16000", "-ac", "1", wav],
                check=True,
            )
            subprocess.run(
                [FF, "-v", "error", "-i", wav, "-f", "s16le", pcm], check=True
            )
            subprocess.run([exe, "-q", "-f", "json", "-o", lips, wav], check=True)
            opts.update(
                lips=str(lips), pcm=str(pcm), seconds=pcm.stat().st_size / 32000
            )
            command += [
                "-i",
                str(args.voice),
                "-map",
                "0:v",
                "-map",
                "1:a:0",
                "-c:a",
                "pcm_s16le",
            ]
        command += [
            "-c:v",
            "prores_ks",
            "-profile:v",
            "4",
            "-pix_fmt",
            "yuva444p10le",
            "-threads",
            "4",
            str(args.output),
        ]
        cfg = folder / "job.json"
        cfg.write_text(json.dumps(opts))
        with subprocess.Popen(
            ["node", ROOT / "render.cjs", cfg], stdout=subprocess.PIPE
        ) as frames:
            result = subprocess.run(command, stdin=frames.stdout)
            frames.stdout.close()
            result.check_returncode()
            if frames.wait():
                raise RuntimeError("Incomplete frame stream")


if __name__ == "__main__":
    run()
