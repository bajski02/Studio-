"""Check the production rig in memory. No episode rendering or audio needed."""

import unittest
import numpy as np
from pipeline import animation
from pipeline.animation.rune import InkActor, MOVES, EMOTIONS, SpeechTrack
from pipeline.animation.rune.pack import POSES, reaction


class InkTests(unittest.TestCase):
    def test_voice_is_local(self):
        a = animation._actor(252, 350)
        self.assertIsInstance(a, InkActor)
        shapes = []
        for key in "ABCDEFGHX":
            track = SpeechTrack([dict(start=0, end=1, value=key)])
            im = np.asarray(a.render(0.32, "idle", "warm", speech=track.at(0.5), framing="face"))
            if shapes:
                np.testing.assert_array_equal(im[:160], shapes[0][:160])
            shapes.append(im)
        self.assertEqual(len({s.tobytes() for s in shapes}), 9)

    def test_expressions(self):
        a = InkActor(198, 275)
        images = {a.render(0.32, "idle", mood, framing="face").tobytes() for mood in EMOTIONS}
        self.assertEqual(len(images), 24)

    def test_transition_and_feet(self):
        a = InkActor(216, 384)
        for move in MOVES:
            first = a.render(0.41, move, "sad", framing="full", clock=3)
            left, top, right, bottom = first.getbbox()
            self.assertGreater(min(left, top, 216 - right, 384 - bottom), 0)
            second = a.render(
                0,
                "listen",
                "warm",
                framing="full",
                previous_move=move,
                previous_emotion="sad",
                previous_t=0.41,
                clock=3,
            )
            self.assertEqual(first.tobytes(), second.tobytes())

    def test_pose_cutouts(self):
        for name in POSES:
            im = reaction(name)
            self.assertEqual(im.mode, "RGBA")
            x, y, r, b = im.getbbox()
            self.assertGreater(min(x, y, im.width - r, im.height - b), 0)
            self.assertGreater(np.count_nonzero(np.asarray(im)[:, :, 3]), 80000)
