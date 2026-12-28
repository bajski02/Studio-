"""Exercise real HTTP handlers and worker, replacing only the media engine."""

import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZipFile

from fastapi.testclient import TestClient
from PIL import Image

from app import server


class StudioAPI(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.enterContext(patch.object(server, "ROOT", self.root))
        self.run_media = self.enterContext(
            patch.object(server.pipeline, "run", side_effect=self.media, create=True)
        )
        self.client = self.enterContext(TestClient(server.app, base_url="http://127.0.0.1:8765"))

    def media(self, source, dest, settings, progress, edit=None):
        progress(30, "Rendering")
        if not source.read_bytes():
            raise ValueError("No speech found.")
        for f in (*server.EXPORTS, "voice.wav", "private.txt"):
            (dest / f).write_bytes(b"test-data")
        return {
            "seconds": 6.0,
            "model": settings["model"],
            "lips": "test double",
            "publish": {"title": "Title"},
            "scenes": [{"start": 0, "end": 6, "place": "airport", "action": "walk", "text": "A scene."}],
        }

    def jobs(self):
        server.app.state.studio.pending.join()
        return self.client.get("/api/state").json()["jobs"]

    def test_batch_downloads_and_scene(self):
        items = [("files", (f"voice-{i}.mp3", b"dummy")) for i in range(10)]
        response = self.client.post(
            "/api/generate", files=items, data={"settings": json.dumps({"width": 720})}
        )
        self.assertEqual(response.status_code, 200, response.text)
        uid = response.json()["id"]
        jobs = self.jobs()
        self.assertEqual(len(jobs), 10)
        self.assertTrue(all(j["status"] == "done" for j in jobs))
        self.assertEqual(self.run_media.call_args.args[2]["width"], 720)
        self.assertEqual(
            self.client.get("/api/video/" + uid, headers={"Range": "bytes=0-3"}).content, b"test"
        )
        for url, count in [("/api/all", 10), ("/api/export/" + uid, 1)]:
            with ZipFile(io.BytesIO(self.client.get(url).content)) as archive:
                self.assertEqual(len(archive.namelist()), count * 5)
                self.assertEqual({Path(name).name for name in archive.namelist()}, set(server.EXPORTS))
        path = "/api/scene/" + uid
        self.assertEqual(self.client.post(path + "/5", json={}).status_code, 422)
        self.assertEqual(
            self.client.post(path + "/0", json={"place": "cafe", "action": "auto"}).status_code, 200
        )
        self.jobs()
        self.assertEqual(self.run_media.call_args.kwargs["edit"], (0, "cafe", "auto"))

    def test_error_retry(self):
        self.run_media.side_effect = ValueError("Missing speech model")
        with self.assertLogs("uvicorn.error", level="ERROR"):
            response = self.client.post("/api/generate", files={"files": ("bad.webm", b"take")})
            uid = response.json()["id"]
            self.assertEqual(self.jobs()[0]["error"], "Missing speech model")
        self.run_media.side_effect = self.media
        self.assertEqual(self.client.post("/api/retry/" + uid).status_code, 200)
        self.assertEqual(self.jobs()[0]["status"], "done")
        self.assertEqual(self.client.post("/api/retry/" + uid).status_code, 409)

    def test_local_scope_and_input(self):
        for headers in [
            {"host": "external.example"},
            {"origin": "https://example.com"},
            {"sec-fetch-site": "cross-site"},
        ]:
            self.assertEqual(self.client.get("/api/state", headers=headers).status_code, 403)
        self.assertEqual(self.client.get("/api/video/unknown").status_code, 404)
        response = self.client.post(
            "/api/generate", files=[("files", ("one.mp3", b"ok")), ("files", ("two.exe", b"no"))]
        )
        self.assertEqual(response.status_code, 422)
        for settings in [
            {"place": "../file"},
            {"action": "skip"},
            {"music": "../../any.mp3"},
            {"width": 1234},
        ]:
            response = self.client.post(
                "/api/generate",
                files={"files": ("one.mp3", b"a")},
                data={"settings": json.dumps(settings)},
            )
            self.assertEqual(response.status_code, 422)
        self.assertFalse(self.jobs())
        self.assertFalse(list((self.root / "recordings").iterdir()))

    def test_asset_library(self):
        image = io.BytesIO()
        Image.new("RGB", (20, 20)).save(image, "PNG")
        res = self.client.post(
            "/api/asset/backgrounds", files={"file": ("../../my photo.png", image.getvalue())}
        )
        key = res.json()["id"]
        self.assertTrue((self.root / "local/backgrounds" / (key + ".png")).is_file())
        self.assertIn(key, self.client.get("/api/state").json()["places"])
        self.assertEqual(
            self.client.post("/api/asset/music", files={"file": ("track.mp3", b"junk")}).status_code, 422
        )

    def test_interrupted_work_can_restart(self):
        res = self.client.post("/api/generate", files={"files": ("take.wav", b"voice")})
        uid = res.json()["id"]
        self.assertEqual(self.jobs()[0]["status"], "done")
        file = self.root / "local/jobs" / (uid + ".json")
        item = json.loads(file.read_text())
        item["status"] = "running"
        file.write_text(json.dumps(item))
        restarted = server.Production()
        try:
            self.assertEqual(restarted.get(uid)["status"], "error")
            restarted.requeue(uid)
            restarted.pending.join()
            self.assertEqual(restarted.get(uid)["status"], "done")
        finally:
            restarted.pending.put(None)
            restarted.worker.join(timeout=2)
