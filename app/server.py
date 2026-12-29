"""Local UI, persistent single-worker queue, and download endpoints."""

from __future__ import annotations

import io
import json
import logging
import os
import queue
import re
import shutil
import tempfile
import threading
import time
import uuid
import webbrowser
import zipfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from PIL import Image, ImageOps
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.background import BackgroundTask

import pipeline
from pipeline import animation

ROOT = animation.ROOT
MIB = 1024**2
AUDIO = {".mp3", ".m4a", ".wav", ".webm", ".ogg", ".opus", ".flac", ".aac"}
EXPORTS = ("video.mp4", "captions.srt", "publish.json", "scenes.json", "publish.txt")
PORT = 8765
log = logging.getLogger("uvicorn.error")


class Choice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    place: str = "auto"
    action: str = "auto"
    emotion: str = "auto"
    framing: str = "bust"


class Settings(Choice):
    width: Literal[540, 720, 1080] = 1080
    intensity: float = Field(default=1, ge=0, le=1.5)
    captions: Literal["highlight", "plain", "off"] = "highlight"
    limit: Literal[0, 30, 60, 90] = 0
    character: str = "RUNE"
    music: str = "off"
    sfx: bool = True
    model: Literal["base.en", "tiny.en", "small"] = "base.en"


def catalog():
    backgrounds = sorted(p.stem for p in (ROOT / "local/backgrounds").glob("*.png") if p.is_file())
    music = sorted(
        p.name for p in (ROOT / "local/music").glob("*") if p.suffix in {".wav", ".mp3"} and p.is_file()
    )
    return {
        "characters": list(animation.PALETTES),
        "graphiteActions": animation.graphite.ACTIONS,
        "runeActions": list(animation.rune.MOVES),
        "emotions": list(animation.rune.EMOTIONS),
        "framings": list(animation.FRAMINGS),
        "photos": backgrounds,
        "places": list(animation.PLACES) + backgrounds,
        "actions": list(animation.ACTIONS),
        "music": music,
    }


def validate(choice, allow_auto=True):
    assets = catalog()
    auto = ["auto"] if allow_auto else []
    actions = assets["actions"] + assets["runeActions"]
    if isinstance(choice, Settings):
        actions = assets["runeActions"] if choice.character == "RUNE" else assets["actions"]
    if choice.emotion not in ["auto", *assets["emotions"]] or choice.framing not in assets["framings"]:
        raise HTTPException(422, "Unknown expression or framing.")
    if choice.place not in assets["places"] + auto or choice.action not in actions + auto:
        raise HTTPException(422, "Unknown background or animation.")
    if isinstance(choice, Settings) and (
        choice.character not in assets["characters"] or choice.music not in assets["music"] + ["off"]
    ):
        raise HTTPException(422, "Unknown character or music file.")


def slug(name):
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", Path(name).stem).strip("_")[:50] or "story"


class Production:
    def __init__(self):
        self.lock = threading.RLock()
        self.jobs = {}
        self.pending = queue.Queue()
        self.dir = ROOT / "local/jobs"
        for folder in [
            self.dir,
            ROOT / "recordings",
            ROOT / "exports",
            ROOT / "local/backgrounds",
            ROOT / "local/music",
        ]:
            folder.mkdir(parents=True, exist_ok=True)
        for file in self.dir.glob("*.json"):
            try:
                item = json.loads(file.read_text(encoding="utf-8"))
                if (
                    not re.fullmatch("[0-9a-f]{32}", file.stem)
                    or item["id"] != file.stem
                    or item["suffix"] not in AUDIO
                ):
                    continue
                if item["status"] in ("running", "queued"):
                    item.update(
                        status="error", error="Studio closed before completion. Retry this recording."
                    )
                elif (
                    item["status"] == "done"
                    and not (ROOT / "exports" / file.stem / "video.mp4").is_file()
                ):
                    item.update(status="error", error="MP4 missing. Retry to generate another copy.")
                self.jobs[file.stem] = item
            except (ValueError, OSError, KeyError, TypeError):
                log.warning("Skipped unreadable job state %s", file.name)
        self.worker = threading.Thread(target=self.loop, daemon=True)
        self.worker.start()

    def save(self, item):
        file = self.dir / (item["id"] + ".json")
        temp = file.with_suffix(".tmp")
        temp.write_text(json.dumps(item, ensure_ascii=False), encoding="utf-8")
        temp.replace(file)

    def get(self, uid, status=None):
        with self.lock:
            item = self.jobs.get(uid)
            if not item:
                raise HTTPException(404, "Unknown recording.")
            if status and item["status"] != status:
                raise HTTPException(409, "The recording is no longer in the expected state.")
            return item.copy()

    def submit(self, entries, opts):
        # Write the full batch before starting it. Never use a client-supplied path.
        batch = []
        with self.lock:
            try:
                for name, data in entries:
                    uid = uuid.uuid4().hex
                    suffix = Path(name).suffix.lower()
                    item = {
                        "id": uid,
                        "name": name,
                        "suffix": suffix,
                        "created": time.time_ns(),
                        "status": "queued",
                        "stage": "Queued",
                        "progress": 0,
                        "settings": opts.model_dump(),
                    }
                    batch.append(item)
                    with (ROOT / "recordings" / (uid + suffix)).open("xb") as f:
                        shutil.copyfileobj(data, f)
                    self.save(item)
            except Exception:
                for item in batch:
                    (ROOT / "recordings" / (item["id"] + item["suffix"])).unlink(missing_ok=True)
                    (self.dir / (item["id"] + ".json")).unlink(missing_ok=True)
                raise
            for item in batch:
                self.jobs[item["id"]] = item
                self.pending.put(item["id"])
        return {"id": batch[0]["id"]}

    def requeue(self, uid, edit=None):
        with self.lock:
            item = self.get(uid, "done" if edit else "error")
            if edit:
                if not 0 <= edit[0] < len(item.get("scenes", [])):
                    raise HTTPException(422, "Unknown scene.")
                item["edit"] = edit
            item.update(status="queued", stage="Queued", progress=0, error="")
            self.save(item)
            self.jobs[uid] = item
            self.pending.put(uid)
        return {"id": uid}

    def loop(self):
        while (uid := self.pending.get()) is not None:
            with self.lock:
                item = self.jobs[uid]
                item.update(status="running", stage="Starting")

            def progress(percent, stage, job=item):
                with self.lock:
                    job.update(progress=max(0, min(100, int(percent))), stage=stage)

            start = time.monotonic()
            try:
                dest = ROOT / "exports" / uid
                dest.mkdir(exist_ok=True)
                result = pipeline.run(
                    ROOT / "recordings" / (uid + item["suffix"]),
                    dest,
                    item["settings"].copy(),
                    progress,
                    edit=tuple(item["edit"]) if item.get("edit") else None,
                )
                if not (dest / "video.mp4").is_file():
                    raise RuntimeError("Rendering finished without an MP4.")
                updates = {k: result[k] for k in ("seconds", "scenes", "publish", "lips", "model")}
                updates.update(status="done", progress=100, stage="Ready", edit=None)
            except Exception as exc:
                log.exception("Render failed for %s", uid)
                updates = {"status": "error", "error": str(exc)[:800] or type(exc).__name__}
            with self.lock:
                item.update(updates, elapsed=round(time.monotonic() - start, 2))
                try:
                    self.save(item)
                except Exception:
                    log.exception("Could not save state for %s", uid)
            self.pending.task_done()


@asynccontextmanager
async def lifespan(app):
    app.state.studio = Production()
    try:
        yield
    finally:
        app.state.studio.pending.put(None)


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def local_only(request: Request, call_next):
    host = request.headers.get("host", "").lower()
    origin = request.headers.get("origin")
    if (
        not re.fullmatch(r"(127\.0\.0\.1|localhost)(:\d{1,5})?", host)
        or (origin is not None and origin != "http://" + host)
        or request.headers.get("sec-fetch-site") in {"cross-site", "same-site"}
    ):
        return JSONResponse({"detail": "Local requests only."}, status_code=403)
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if not size.isdigit() or len(size) > 10 or int(size) > 512 * MIB:
            return JSONResponse({"detail": "Use batches smaller than 512 MiB."}, status_code=413)
    res = await call_next(request)
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers["X-Frame-Options"] = "DENY"
    res.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    res.headers["Cache-Control"] = "no-store"
    return res


@app.get("/")
def home():
    return FileResponse(Path(__file__).with_name("index.html"), media_type="text/html")


@app.get("/api/state")
def state():
    studio = app.state.studio
    with studio.lock:
        jobs = sorted(studio.jobs.values(), key=lambda j: j["created"], reverse=True)
        return dict(
            jobs=[
                {k: v for k, v in j.items() if k not in {"suffix", "settings", "created", "edit"}}
                for j in jobs
            ],
            **catalog(),
        )


@app.get("/api/art/{character}/{place}/{action}")
def art(character: str, place: str, action: str, emotion: str = "auto", framing: str = "bust"):
    choice = Settings(character=character, place=place, action=action, emotion=emotion, framing=framing)
    validate(choice, allow_auto=False)
    data = io.BytesIO()
    animation.preview(character, place, action, emotion, framing).save(data, "JPEG", quality=90)
    return Response(data.getvalue(), media_type="image/jpeg")


@app.post("/api/generate")
def generate(files: list[UploadFile], settings: str = Form("{}")):
    try:
        opts = Settings.model_validate_json(settings)
    except ValidationError:
        raise HTTPException(422, "Check video settings.") from None
    validate(opts)
    if not 1 <= len(files) <= 32:
        raise HTTPException(413, "Select between 1 and 32 recordings.")
    entries = []
    for file in files:
        name = (file.filename or "").replace("\\", "/").split("/")[-1]
        if len(name) > 255 or Path(name).suffix.lower() not in AUDIO:
            raise HTTPException(422, "Use MP3, WAV, M4A, WebM, OGG, Opus, FLAC or AAC recordings.")
        if not file.size or file.size > 100 * MIB:
            raise HTTPException(413, "Each recording must be nonempty and at most 100 MiB.")
        entries.append((name, file.file))
    return app.state.studio.submit(entries, opts)


@app.post("/api/demo")
def demo():
    with (ROOT / "tests/demo.mp3").open("rb") as f:
        return app.state.studio.submit([("Sample narration.mp3", f)], Settings())


@app.post("/api/retry/{uid}")
def retry(uid: str):
    return app.state.studio.requeue(uid)


@app.post("/api/scene/{uid}/{index}")
def scene(uid: str, index: int, choice: Choice):
    validate(choice)
    edit = (index, choice.place, choice.action)
    if choice.emotion != "auto":
        edit += (choice.emotion, choice.framing)
    return app.state.studio.requeue(uid, edit)


@app.post("/api/asset/{kind}")
def asset(kind: Literal["backgrounds", "music"], file: UploadFile):
    name = file.filename or ""
    key = slug(name) + "_" + uuid.uuid4().hex[:6]
    folder = ROOT / "local" / kind
    if not file.size or file.size > (16 if kind == "backgrounds" else 100) * MIB:
        raise HTTPException(413, "Use a background up to 16 MiB or music up to 100 MiB.")
    if kind == "backgrounds":
        try:
            with Image.open(file.file, formats=["JPEG", "PNG"]) as image:
                if image.width * image.height > 24_000_000:
                    raise HTTPException(413, "Backgrounds must be 24 megapixels or less.")
                image.thumbnail((2160, 3840))
                result = ImageOps.exif_transpose(image).convert("RGB")
        except (OSError, ValueError, Image.DecompressionBombError):
            raise HTTPException(422, "Upload a valid JPEG or PNG.") from None
        result.save(folder / (key + ".png"), "PNG")
    else:
        ext = Path(name).suffix.lower()
        header = file.file.read(12)
        file.file.seek(0)
        if not (
            (ext == ".wav" and header[:4] == b"RIFF" and header[8:] == b"WAVE")
            or (
                ext == ".mp3"
                and (header.startswith(b"ID3") or header[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"))
            )
        ):
            raise HTTPException(422, "Upload an MP3 or WAV soundtrack.")
        key += ext
        with (folder / key).open("xb") as out:
            shutil.copyfileobj(file.file, out)
    return {"id": key}


@app.get("/api/video/{uid}")
def video(uid: str):
    app.state.studio.get(uid, "done")
    return FileResponse(ROOT / "exports" / uid / "video.mp4", media_type="video/mp4")


def archive(jobs, name):
    if not jobs:
        raise HTTPException(404, "No completed videos yet.")
    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as f:
        path = Path(f.name)
    try:
        with zipfile.ZipFile(path, "w") as z:
            for item in jobs:
                base = slug(item["name"]) + "_" + item["id"][:8]
                for filename in EXPORTS:
                    source = ROOT / "exports" / item["id"] / filename
                    if source.is_file():
                        z.write(source, base + "/" + filename)
        return FileResponse(
            path,
            media_type="application/zip",
            filename=name,
            background=BackgroundTask(path.unlink, missing_ok=True),
        )
    except Exception:
        path.unlink(missing_ok=True)
        raise


@app.get("/api/export/{uid}")
def export(uid: str):
    job = app.state.studio.get(uid, "done")
    return archive([job], slug(job["name"]) + ".zip")


@app.get("/api/all")
def export_all():
    return archive([j for j in state()["jobs"] if j["status"] == "done"], "Content-Studio.zip")


if __name__ == "__main__":
    if not os.environ.get("STUDIO_NO_BROWSER"):
        threading.Timer(1.3, webbrowser.open, args=(f"http://127.0.0.1:{PORT}/",)).start()
    uvicorn.run(app, host="127.0.0.1", port=PORT, access_log=False)
