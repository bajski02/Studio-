import unittest
import numpy as np
from pipeline.animation.speech import track, articulate
from pipeline.animation.graphite import layers


class Speech(unittest.TestCase):
    def test_rest_and_closure(self):
        self.assertFalse(track(np.zeros(16000), []).any())
        cue = track(np.full(16000, 5000), [dict(text="Bro,", start=0.45, end=0.8)])
        self.assertLess(cue[44, 0], cue[60, 0])
        self.assertGreater(cue[60, 1], 0.9)

    def test_articulation(self):
        head = layers("crossbody")[0].copy()
        original = head.tobytes()
        articulate(head, (0, 0))
        self.assertEqual(head.tobytes(), original)
        articulate(head, (0.8, 0.4))
        self.assertNotEqual(head.tobytes(), original)
