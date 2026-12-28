import json
import os
import unittest
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

import pipeline
from pipeline import animation, audio, storytelling


class Studio(unittest.TestCase):
    def test_audio_master(self):
        with TemporaryDirectory() as folder:
            dest = Path(folder)
            dur = audio.clean(
                animation.ROOT / "tests/demo.mp3", dest / "clean.wav", 3, dest / "master.wav"
            )
            self.assertEqual(dur, 3)
            for name, rate in [("master", 48000), ("clean", 16000)]:
                with wave.open(str(dest / (name + ".wav")), "rb") as f:
                    self.assertEqual(f.getframerate(), rate)
                    self.assertEqual(f.getnframes(), 3 * rate)

    def test_tuition_story(self):
        lines = [
            "I paid tuition.",
            "I opened my wallet.",
            "I checked my bank account.",
            "Then I called home.",
        ]
        words = [dict(text=t, start=i * 2, end=i * 2 + 1.5) for i, t in enumerate(lines)]
        scenes = storytelling.plan(words, 8, {})
        self.assertEqual([s["action"] for s in scenes], ["bill", "wallet", "balance", "call"])
        self.assertEqual(scenes[0]["start"], 0)
        self.assertEqual(scenes[-1]["end"], 8)
        self.assertEqual(scenes[1]["place"], scenes[0]["place"])
        for a, b in zip(scenes, scenes[1:]):
            self.assertEqual(a["end"], b["start"])
        self.assertIn("#Tuition", storytelling.publish(scenes)["hashtags"])
        self.assertEqual(
            [s["place"] for s in storytelling.plan(words, 8, {"place": "office"})], ["office"] * 4
        )

    def test_rig(self):
        for i, a in enumerate(animation.ACTIONS):
            scene = dict(
                action=a,
                place=animation.PLACES[i % 9],
                start=0,
                mood=list(animation.BROWS)[i % 7],
                variant=i,
            )
            image = animation.frame(scene, 1.234, list(animation.MOUTHS)[i % 9], width=270)
            self.assertEqual(image.size, (270, 480))
            self.assertGreater(image.getextrema()[0][1] - image.getextrema()[0][0], 100)

    @unittest.skipUnless(os.environ.get("STUDIO_FULL_TEST"), "Set STUDIO_FULL_TEST=1 for an actual video")
    def test_render_and_retake(self):
        with TemporaryDirectory() as temp:
            dest = Path(temp)
            source = animation.ROOT / "tests/demo.mp3"
            opts = dict(width=540)
            result = pipeline.run(source, dest, opts)
            self.assertEqual(result["lips"], "rhubarb")
            self.assertGreater(len(result["scenes"]), 1)
            self.assertTrue((dest / "captions.srt").read_text(encoding="utf8").strip())
            original = (dest / "piece0000.mp4").read_bytes()
            unchanged = (dest / "piece0001.mp4").read_bytes()
            first = result["scenes"][0]["place"]
            new_place = "street" if first == "cafe" else "cafe"
            pipeline.run(source, dest, opts, edit=(0, new_place, "think"))
            self.assertNotEqual(original, (dest / "piece0000.mp4").read_bytes())
            self.assertEqual(unchanged, (dest / "piece0001.mp4").read_bytes())
            self.assertEqual(
                json.loads((dest / "scenes.json").read_text(encoding="utf8"))[0]["place"], new_place
            )
            self.assertGreater((dest / "video.mp4").stat().st_size, 1000)
