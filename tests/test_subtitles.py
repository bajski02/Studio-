import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageColor

from pipeline import subtitles


def phrase(text):
    return [
        {"start": 0.3 * i, "end": 0.3 * i + 0.28, "text": word} for i, word in enumerate(text.split())
    ]


class CaptionTests(unittest.TestCase):
    def test_phrasing(self):
        words = phrase("So I opened my wallet. Then I saw the tuition bill.")
        groups = subtitles.group(words)
        self.assertEqual(" ".join(g["text"] for g in groups), " ".join(w["text"] for w in words))
        self.assertTrue(any(g["text"].endswith("wallet.") for g in groups))
        self.assertTrue(all(2 <= len(g["words"]) <= 5 for g in groups))
        self.assertTrue(all(a["end"] <= b["start"] for a, b in zip(groups, groups[1:])))
        self.assertEqual([], subtitles.group([]))

    def test_pause_and_srt(self):
        words = phrase("Ćao mama")
        words[1].update(start=60.01, end=60.48)
        groups = subtitles.group(words)
        self.assertEqual(len(groups), 2)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "captions.srt"
            subtitles.save_srt(groups, path)
            self.assertIn("Ćao\n\n2\n00:01:00,010 --> 00:01:00,480\nmama", path.read_text("utf8"))

    def test_caption_placement_and_style(self):
        for width in [270, 540, 720, 1080]:
            for text in ("I have tuition bills.", "international entrepreneurship", "W" * 40):
                groups = subtitles.group(phrase(text))
                image = Image.new("RGB", (width, width * 16 // 9))
                subtitles.draw(image, groups, 0, "off")
                subtitles.draw(image, groups, 20, "highlight")
                self.assertIsNone(image.getbbox())
                subtitles.draw(image, groups, 0.1, "plain")
                x, y, right, bottom = image.getbbox()
                self.assertLessEqual(right - x, 0.78 * width)
                self.assertAlmostEqual((y + bottom) / 2, 0.70 * image.height, delta=1)
                if text.startswith("I "):
                    gold = ImageColor.getrgb(subtitles.GOLD)
                    self.assertNotIn(gold, {color for _, color in image.getcolors(1024)})
                    subtitles.draw(image, groups, 0.1, "highlight")
                    self.assertIn(gold, {color for _, color in image.getcolors(1024)})
