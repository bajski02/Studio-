import tempfile
import unittest
from pathlib import Path
from pipeline import rendering
from pipeline.animation import mini


@unittest.skipUnless(mini.moves(), "Install performer dependencies to test Stevan Mini")
class Mini(unittest.TestCase):
    def test_frames(self):
        scene = dict(place="street", action="wave", mood="warm", entrance=False)
        preview = mini.preview("street", "wave")
        self.assertEqual(preview.size, (540, 960))
        frames = list(
            mini.frames(scene, 270, [dict(start=0, end=1, value="D")], 0, 5, 30, 1)
        )
        self.assertEqual(len({im.tobytes() for im in frames}), 5)

    def test_segment(self):
        scene = dict(
            start=0, end=0.6, place="street", action="talk", mood="warm", entrance=False
        )
        opts = dict(width=270, character=mini.NAME, intensity=1, captions="highlight")
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / "segment.mp4"
            rendering.render_segment(dest, scene, [], [], opts, lambda t: None)
            self.assertGreater(dest.stat().st_size, 1000)
