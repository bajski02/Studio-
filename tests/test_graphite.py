import unittest
from pipeline.animation import graphite as g
from pipeline import rendering, subtitles


class Graphite(unittest.TestCase):
    def test_motion(self):
        for style in g.CARRY.values():
            def pose(action, t, mouth='X'):
                return g.actor(style, action, t, mouth)
            self.assertIsNone(pose('idle', 0).getbbox())
            self.assertTrue(pose('idle', .35).getbbox())
            self.assertNotEqual(pose('idle', 1).tobytes(), pose('idle', 1, 'D').tobytes())
            self.assertEqual(len({pose(a, .83).tobytes() for a in g.ACTIONS}), len(g.ACTIONS))


if __name__ == '__main__':
    from pathlib import Path
    scene = dict(start=0, end=2, action='double take', variant=0, place='street', mood='wry')
    cues = [dict(start=.8, end=1, value='C')]
    groups = subtitles.group([dict(text='Double', start=.4, end=1), dict(text='take', start=1, end=2)])
    opts = dict(width=360, character='Stevan', intensity=1, captions='highlight')
    Path('exports').mkdir(exist_ok=True)
    rendering.render_segment(Path('exports/graphite.mp4'), scene, cues, groups, opts, lambda _: None)
