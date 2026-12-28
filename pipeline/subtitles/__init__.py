"""Short, phrase-aware captions with matching SRT and burned-in timings."""

from bisect import bisect_right
from functools import lru_cache
from operator import itemgetter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = Path(__file__).resolve().parents[2] / "assets" / "DejaVuSans-Bold.ttf"
INK, CREAM, GOLD = "#191E2D", "#FFF7E7", "#FFCE57"


def group(words: list[dict]) -> list[dict]:
    """Find phrase boundaries without changing the transcribed words."""
    # Optimizing the entire sequence keeps a five-word caption from orphaning word six.
    n = len(words)
    cost = [float("inf")] * n + [0]
    stops = [0] * n
    for i in reversed(range(n)):
        for j in range(i + 1, min(i + 5, n) + 1):
            length = len(" ".join(w["text"] for w in words[i:j]))
            duration = words[j - 1]["end"] - words[i]["start"]
            if j > i + 1 and (length > 32 or duration > 2.5):
                break
            punct = words[j - 1]["text"].rstrip("\"'”’)")
            gap = words[j]["start"] - words[j - 1]["end"] if j < n else 0
            penalty = 1 + (j - i - 4) ** 2 * 0.24 + max(0, length - 23) * 0.15
            if punct.endswith((",", ":", ";")) or gap >= 0.18:
                penalty -= 0.95
            if penalty + cost[j] < cost[i]:
                cost[i], stops[i] = penalty + cost[j], j
            if punct.endswith((".", "!", "?")) or gap >= 0.45:
                break

    result = []
    i = 0
    while i < n:
        j = stops[i]
        chunk = words[i:j]
        start = chunk[0]["start"]
        end = chunk[-1]["end"]
        if j < n:
            end = min(end + 0.10, words[j]["start"])
        result.append(
            {
                "start": start,
                "end": max(start + 0.001, end),
                "words": chunk,
                "text": " ".join(w["text"] for w in chunk),
            }
        )
        i = j
    return result


def _stamp(seconds):
    minutes, ms = divmod(round(seconds * 1000), 60000)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{ms // 1000:02},{ms % 1000:03}"


def save_srt(groups, path):
    cues = (
        f"{i}\n{_stamp(g['start'])} --> {_stamp(g['end'])}\n{g['text']}\n"
        for i, g in enumerate(groups, 1)
    )
    Path(path).write_text("\n".join(cues), encoding="utf-8")


@lru_cache(maxsize=32)
def _font(size):
    return ImageFont.truetype(str(FONT), size)


@lru_cache(maxsize=32)
def _card(width, tokens, active):
    """Rasterize once for each highlight change, never per frame."""
    limit = int(0.78 * width)
    pad = max(3, round(0.028 * width))
    inner = limit - 2 * pad
    size = round(width * 0.058)
    while True:
        face = _font(max(1, size))
        space = face.getlength(" ")
        advances = [face.getlength(token) + space for token in tokens]
        total = sum(advances)
        edges = [0, len(tokens)]
        if total - space > inner and len(tokens) > 1:
            split = min(range(1, len(tokens)), key=lambda k: abs(total - 2 * sum(advances[:k])))
            edges.insert(1, split)
        lines = list(zip(edges, edges[1:]))
        lengths = [sum(advances[a:b]) - space for a, b in lines]
        if max(lengths) <= inner or size <= 1:
            break
        size = max(1, min(size - 1, int(size * inner / max(lengths))))

    asc, desc = face.getmetrics()
    line_height = asc + desc
    w = min(limit, round(max(lengths)) + 2 * pad)
    h = line_height * len(lines) + pad
    card = Image.new("RGBA", (w, h))
    painter = ImageDraw.Draw(card)
    painter.rounded_rectangle((0, 0, w - 1, h - 1), radius=round(0.022 * width), fill=INK)
    for index, (a, b) in enumerate(lines):
        x = (w - lengths[index]) / 2
        y = pad // 2 + asc + index * line_height
        for k in range(a, b):
            painter.text(
                (round(x), y), tokens[k], font=face, anchor="ls", fill=GOLD if k == active else CREAM
            )
            x += advances[k]
    return card


def draw(image, groups, time_seconds, style="highlight"):
    if style == "off":
        return
    i = bisect_right(groups, time_seconds, key=itemgetter("start")) - 1
    if i < 0 or time_seconds >= groups[i]["end"]:
        return
    words = groups[i]["words"]
    active = (
        bisect_right(words, time_seconds, key=itemgetter("start")) - 1 if style == "highlight" else -1
    )
    card = _card(image.width, tuple(w["text"] for w in words), active)
    xy = ((image.width - card.width) // 2, round(image.height * 0.70) - card.height // 2)
    image.paste(card, xy, card)
