"""Integration checks that never create or encode media."""

import unittest
from unittest.mock import Mock, call, patch

from fastapi import HTTPException
from PIL import Image

import pipeline
from app import server
from pipeline import animation, rendering


def beat(start, action, place="cafe", mood="wry"):
    return dict(start=start, end=start + 1, action=action, mood=mood, place=place, variant=0)


class RuneStudio(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(server.Settings().character, pipeline.DEFAULTS["character"])
        self.assertEqual(pipeline.DEFAULTS["character"], "RUNE")
        choices = server.catalog()
        self.assertTrue({"RUNE", "Stevan", "Waist"}.issubset(choices["characters"]))
        for action in choices["runeActions"]:
            server.validate(server.Settings(action=action, framing="face", emotion="skeptical"))
        for invalid in [dict(emotion="dancing"), dict(framing="unknown"), dict(action="walk")]:
            with self.assertRaises(HTTPException):
                server.validate(server.Settings(**invalid))
        server.validate(server.Settings(character="Stevan", action="think"))

    def test_camera_continuity_and_retake(self):
        scenes = [beat(0, "bill"), beat(1, "think", "airport"), beat(2, "laugh", "uploaded")]
        pipeline._rune_scenes(scenes, pipeline.DEFAULTS)
        self.assertEqual([s["entrance"] for s in scenes], [True, False, True])
        self.assertEqual(scenes[1]["previous_move"], scenes[0]["action"])
        self.assertEqual(scenes[1]["previous_emotion"], scenes[0]["mood"])
        self.assertEqual(scenes[1]["previous_t"], 1)
        self.assertNotIn("previous_move", scenes[2])
        scenes[1].update(place="uploaded", action="offer", mood="pleased", framing="medium")
        pipeline._rune_scenes(scenes, pipeline.DEFAULTS)
        self.assertNotIn("previous_move", scenes[1])
        self.assertEqual(scenes[2]["previous_move"], "offer")
        self.assertEqual(scenes[2]["previous_emotion"], "pleased")
        self.assertFalse(scenes[2]["entrance"])

    def test_manual_direction_overrides_rules(self):
        scene = beat(0, "explain")
        scene["text"] = "Was it?"
        pipeline._rune_scenes([scene], dict(action="listen", emotion="focused", framing="full"))
        self.assertEqual(
            (scene["action"], scene["mood"], scene["framing"]), ("listen", "focused", "full")
        )

    def test_render_parameters_follow_retake_and_recording(self):
        scenes = [beat(0, "offer"), beat(1, "listen")]
        pipeline._rune_scenes(scenes, pipeline.DEFAULTS)
        speech = dict(open=0.46, wide=0.7, round=0.1, activity=1)
        with patch.object(animation, "_actor") as actor:
            draw = actor.return_value.render
            draw.return_value = Image.new("RGBA", (90, 160))
            animation.frame(scenes[1], 1.25, speech, 90)
            draw.assert_called_once_with(
                0.25,
                move="listen",
                emotion="warm",
                speech=speech,
                framing="bust",
                entrance=False,
                intensity=1,
                clock=1.25,
                previous_move="offer",
                previous_emotion="warm",
                previous_t=1,
            )

    def test_continuous_30fps_clock(self):
        scene = beat(2, "explain")
        scene["end"] = 2.2
        track = Mock()
        # Simulate the encoder to check sample times without rendering or saving.
        with patch.object(rendering.subprocess, "Popen") as encoder, patch.object(
            animation, "frame"
        ) as frame, patch.object(rendering.subtitles, "draw") as captions:
            encoder.return_value.__enter__.return_value.wait.return_value = 0
            rendering.render_segment("unused", scene, [], [], pipeline.DEFAULTS, Mock(), track)
        ticks = [i / rendering.FPS for i in range(60, 66)]
        self.assertEqual(track.at.call_args_list, [call(t) for t in ticks])
        self.assertEqual([c.args[1] for c in frame.call_args_list], ticks)
        self.assertEqual([c.args[2] for c in captions.call_args_list], ticks)
        self.assertTrue(all(c.args[2] is track.at.return_value for c in frame.call_args_list))
