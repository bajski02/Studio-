"""Mouth controls are independent of frame rate, shot boundaries and face art."""

import unittest

import numpy as np

from pipeline.animation.rune.speech import SpeechTrack


def cue(code, start=0.0, end=1.0):
    return dict(value=code, start=start, end=end)


class RuneSpeech(unittest.TestCase):
    def test_all_cues_and_subframe_sampling(self):
        shapes = {key: SpeechTrack([cue(key)]).at(0.50) for key in "XABCDEFGH"}
        self.assertEqual(shapes["X"]["activity"], 0)
        self.assertEqual(shapes["A"]["open"], 0)
        self.assertEqual(shapes["A"]["activity"], 1)
        self.assertGreater(shapes["B"]["teeth"], 0.8)
        self.assertGreater(shapes["C"]["wide"], shapes["F"]["wide"])
        self.assertGreater(shapes["D"]["open"], shapes["C"]["open"])
        self.assertGreater(shapes["E"]["round"], 0.65)
        self.assertGreater(shapes["F"]["round"], shapes["E"]["round"])
        self.assertGreater(shapes["G"]["bite"], 0.9)
        self.assertGreater(shapes["H"]["tongue"], 0.9)
        track = SpeechTrack([cue("D", 0.4, 0.8)])
        before, between, after = [track.at(x)["open"] for x in (0.38, 0.385, 0.39)]
        self.assertLess(before, between)
        self.assertLess(between, after)
        track.at(0.8)["open"] = 1
        self.assertEqual(track.at(0.385)["open"], between)
        for t in [-1, 1.5]:
            self.assertEqual(track.at(t), shapes["X"])

    def test_noise_outside_words_and_silence(self):
        words = [dict(text="hi", start=0.6, end=1.25)]
        silence = np.zeros(32000)
        silent = SpeechTrack([cue("A", 0.6, 1.2)], silence, words)
        self.assertEqual(silent.at(0.9), SpeechTrack([]).at(0.0))
        noise = SpeechTrack([cue("D", 0, 2.0)], silence + 0.10, words)
        self.assertGreater(noise.at(0.9)["open"], 0.8)
        for t in [0.05, 1.9]:
            self.assertEqual(noise.at(t)["activity"], 0)
            self.assertEqual(noise.at(t)["open"], 0)
        with self.assertRaises(ValueError):
            SpeechTrack([], np.zeros((16, 2)))

    def test_short_closures_hold_for_a_frame_at_30_fps(self):
        # A phonetic marker can land between display frames. Duplicate
        # word and cue evidence should make one seal rather than a flutter.
        track = SpeechTrack(
            [cue("D"), cue("A", 0.415, 0.425)],
            words=[dict(text="a", start=0, end=0.48), dict(text="Boat", start=0.48, end=1)],
        )
        for t in np.arange(82, 100) / 200:
            sample = track.at(t)
            self.assertEqual(sample["activity"], 1)
            for key in ("open", "teeth", "bite", "tongue"):
                self.assertEqual(sample[key], 0)
        self.assertGreater(track.at(0.70)["open"], 0.85)

    def test_word_onsets_and_smooth_fallback(self):
        words = [
            dict(text=text, start=i / 2, end=(i + 1) / 2)
            for i, text in enumerate(["oh", "my", "bro", "please", "phone", "psych"])
        ]
        sound = np.full(48000, 0.1)
        for cues in ([], [cue("D", 0, 3)]):
            with self.subTest(cues=cues):
                track = SpeechTrack(cues, sound, words)
                for t in [0.5, 1.0, 1.5]:
                    self.assertEqual(track.at(t)["open"], 0)
                for t in [2.0, 2.5]:
                    self.assertGreater(track.at(t)["open"], 0.75)
                opening = [track.at(t / 30)["open"] for t in range(90)]
                self.assertLess(np.max(np.abs(np.diff(opening))), 0.37)

    def test_expression_does_not_pop_between_syllables(self):
        track = SpeechTrack([cue("C", 0.5, 0.75), cue("C", 0.83, 1.15), cue("X", 1.15, 1.8)])
        self.assertEqual(track.at(0.79)["activity"], 1)
        self.assertEqual(track.at(1.75)["activity"], 0)
        activity = [track.at(t / 30)["activity"] for t in range(54)]
        self.assertLess(np.max(np.abs(np.diff(activity))), 0.26)
