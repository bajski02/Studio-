import os
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np

from pipeline import audio, transcription


class VoiceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name) / "input take.wav"
        self.dest = Path(tmp.name) / "voice.wav"

    def write_tones(self, hz=440):
        sr = 44100
        tone = np.sin(2 * np.pi * hz * np.arange(sr) / sr) * 4000
        gap = np.zeros(sr * 2)
        pcm = np.concatenate([gap, tone, gap, tone, gap]).astype("<i2")
        with wave.open(str(self.source), "wb") as f:
            f.setparams((1, 2, sr, 0, "NONE", ""))
            f.writeframes(pcm.tobytes())

    def test_clean_and_preserve_source(self):
        self.write_tones()
        original = self.source.read_bytes()
        duration = audio.clean(self.source, self.dest)
        self.assertAlmostEqual(duration, 2.8, delta=0.12)
        with wave.open(str(self.dest), "rb") as f:
            self.assertEqual(f.getparams()[:3], (1, 2, 16000))
            self.assertEqual(duration, f.getnframes() / 16000)
        self.assertEqual(audio.clean(self.source, self.dest, 1), 1.0)
        self.assertEqual(original, self.source.read_bytes())

    def test_reject_silent_and_corrupt(self):
        self.write_tones(hz=0)
        with self.assertRaisesRegex(ValueError, "No audible"):
            audio.clean(self.source, self.dest)
        self.source.write_bytes(b"This is not a WAV file.")
        with self.assertRaisesRegex(ValueError, "FFmpeg"):
            audio.clean(self.source, self.dest)
        self.assertFalse(self.dest.exists())

    def test_report_fallback(self):
        self.write_tones()
        duration = audio.clean(self.source, self.dest)
        with patch.object(transcription, "_binary", return_value=None):
            cues, engine = transcription.lips(self.dest, [])
        self.assertIn("amplitude", engine)
        self.assertEqual(cues[0]["value"], "X")
        self.assertGreater(len(cues), 2)
        self.assertAlmostEqual(cues[-1]["end"], duration, places=3)

    @unittest.skipUnless(os.getenv("STUDIO_TEST_WAV"), "Set STUDIO_TEST_WAV to test model and Rhubarb")
    def test_real_narration(self):
        duration = audio.clean(Path(os.environ["STUDIO_TEST_WAV"]), self.dest)
        words = transcription.transcribe(self.dest)
        self.assertTrue(words)
        self.assertTrue(all(0 <= w["start"] < w["end"] <= duration + 0.001 for w in words))
        cues, engine = transcription.lips(self.dest, words)
        self.assertEqual(engine, "rhubarb")
        self.assertTrue(all(c["value"] in "ABCDEFGHX" for c in cues))
        self.assertGreater(len(set(c["value"] for c in cues)), 1)
        self.assertAlmostEqual(cues[-1]["end"], duration, delta=0.02)
