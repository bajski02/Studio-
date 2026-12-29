"""In-memory regression checks for the standing RUNE rig. No video output."""

import unittest
import numpy as np
from pipeline.animation.rune import MOVES, EMOTIONS, Actor, SpeechTrack
from pipeline.animation.rune.actor import _bones
from pipeline.animation.rune.motion import sample


class RuneActor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actor = Actor(252, 448)

    def test_expressions_and_wink(self):
        frames = set()
        for emotion in EMOTIONS:
            frame = self.actor.render(0.32, "idle", emotion, framing="face")
            self.assertEqual(frame.mode, "RGBA")
            self.assertEqual(frame.size, (252, 448))
            frames.add(frame.tobytes())
        self.assertEqual(len(frames), 24)
        _, p, blink, _ = sample(0.32, 0.32, "idle", "wink", 1, None, None, 0)
        self.assertEqual((p[3], blink), (0, 0))
        self.assertGreater(p[4], 0.8)

    def test_gestures_are_separate_and_feet_stay_planted(self):
        poses = set()
        for move in MOVES:
            im = self.actor.render(0.38, move, framing="full", intensity=1.25)
            poses.add(im.tobytes())
            l, t, r, b = im.getbbox()
            self.assertTrue(l > 0 and t > 0 and r < im.width and b < im.height, move)
            self.assertEqual(
                im.crop((0, 288, 252, 448)).tobytes(),
                self.actor.render(0.38, "idle", framing="full", intensity=1.25)
                .crop((0, 288, 252, 448))
                .tobytes(),
            )
        self.assertEqual(len(poses), 18)

    def test_joint_warp_does_not_fold(self):
        # A negative Jacobian reverses a patch of the drawing at a joint.
        y, x = np.mgrid[0:900:6, 200:1020:6].astype("f")
        for move in MOVES:
            for t in (0.15, 0.36, 0.48, 0.68, 1.1):
                m, *_ = sample(t, t, move, "warm", 1.25, None, None, 0)
                u, v = _bones(x, y, m.astype("f"), 0.5)
                uy, ux = np.gradient(u, 6)
                vy, vx = np.gradient(v, 6)
                inside = (
                    self.actor.levels[0][
                        np.clip(v.astype(int), 0, 1535), np.clip(u.astype(int), 0, 1023), 3
                    ]
                    > 120
                )
                self.assertGreater((ux * vy - uy * vx)[inside].min(), 0.2, (move, t))

    def test_speech_does_not_move_hair_eyes_or_hoodie(self):
        frames = []
        for code in "XABCDEFGH":
            s = SpeechTrack([dict(start=0, end=1, value=code)]).at(0.5)
            frames.append(np.array(self.actor.render(0.46, "idle", "warm", s, framing="face")))
        self.assertEqual(len({im.tobytes() for im in frames}), 9)
        for im in frames[1:]:
            np.testing.assert_array_equal(frames[0][:163], im[:163])
            np.testing.assert_array_equal(frames[0][275:], im[275:])

    def test_edit_continuity_and_random_access(self):
        kwargs = dict(speech=dict(open=0.4, wide=0.56), clock=1.99)
        original = self.actor.render(0.34, "nod", "smug", **kwargs)
        start = self.actor.render(
            0,
            "question",
            "worried",
            previous_move="nod",
            previous_emotion="smug",
            previous_t=0.34,
            **kwargs
        )
        self.assertEqual(original.tobytes(), start.tobytes())
        self.actor.render(3.24, "shrug", "angry", framing="medium")
        self.assertEqual(
            original.tobytes(), self.actor.render(0.34, "nod", "smug", **kwargs).tobytes()
        )

    def test_draw_in_completes(self):
        self.assertIsNone(self.actor.render(0, entrance=True).getbbox())
        half = np.asarray(self.actor.render(0.16, entrance=True))[:, :, 3]
        done = self.actor.render(0.5, entrance=True)
        self.assertGreater(half.sum(), 0)
        self.assertLess(half.sum(), np.asarray(done)[:, :, 3].sum())
        self.assertEqual(done.tobytes(), self.actor.render(0.5).tobytes())
