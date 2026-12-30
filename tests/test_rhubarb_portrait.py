import json
import tempfile
import unittest
from unittest.mock import patch
import numpy as np

from pipeline.animation.rune.rhubarb import RhubarbTrack, correct, recognize

class TestRhubarbPortrait(unittest.TestCase):
    rows = [dict(start=0, end=.2, value='X'),dict(start=.2,end=.5,value='E'),
            dict(start=.5,end=1.,value='X')]

    def test_contacts(self):
        rows = correct(self.rows, [[.2,.29,'A'],[.36,.48,'F']])
        voice = np.sin(np.arange(16000)*.12)*.21
        track = RhubarbTrack(rows,voice)
        self.assertGreater(track.at(.22)['weights']['A'],.99)
        self.assertGreater(track.at(.39)['weights']['F'],.99)
        self.assertEqual(track.at(.8)['weights']['X'],1.)
        self.assertEqual(self.rows[1]['value'],'E')
        for t in np.arange(0,1,.005):
            self.assertAlmostEqual(sum(track.at(t)['weights'].values()),1)

    def test_no_amplitude_fallback(self):
        with patch('pipeline.transcription._binary', return_value=None):
            with self.assertRaises(RuntimeError):
                recognize('.',[],[])

    def test_cache(self):
        words=[dict(text='hello')]
        data=json.dumps(dict(mouthCues=self.rows)).encode()
        with tempfile.TemporaryDirectory() as job, patch('pipeline.transcription._binary',return_value='rhubarb'), patch('subprocess.check_output',return_value=data) as call:
            for _ in range(2):
                self.assertEqual(recognize(job,[5,2,1],words),self.rows)
            self.assertEqual(call.call_count,1)
            recognize(job,[7,2,1],words)
            recognize(job,[7,2,1],[dict(text='hi')])
            self.assertEqual(call.call_count,3)
