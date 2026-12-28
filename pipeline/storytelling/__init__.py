"""Local English beat detector. No external model or upload."""

import json
import re
from collections import Counter

from pipeline.animation import ROOT

RULES = json.loads((ROOT / "config/story.json").read_text())


def match(pattern, text):
    return re.search(r"\b(?:" + pattern + r")\b", text, re.I)


def beats(words):
    start = 0
    for i, w in enumerate(words):
        last = i + 1 == len(words)
        pause = 0 if last else words[i + 1]["start"] - w["end"]
        duration = w["end"] - words[start]["start"]
        punctuation = w["text"].endswith((".", "?", "!"))
        clause = w["text"].endswith((",", ":", ";"))
        if (
            last
            or (pause >= 0.50 and duration >= 0.48)
            or (duration >= 0.84 and (pause >= 0.4 or punctuation or (clause and duration >= 1.1)))
            or duration >= 4.7
        ):
            yield words[start : i + 1]
            start = i + 1


def plan(words, seconds, settings):
    scenes = []
    last = "cafe"
    for part in beats(words):
        start = round(max(0, part[0]["start"] - 0.10), 3) if scenes else 0
        text = " ".join(w["text"] for w in part)
        if scenes and (seconds - start < 0.6 or start - scenes[-1]["start"] < 0.76):
            scenes[-1]["text"] += " " + text
            continue
        action = ["explain", "think", "sit", "explain"][len(scenes) % 4]
        place, mood, topic = last, "wry", ""
        for pattern, location, gesture, feeling, tag in RULES:
            if match(pattern, text):
                place, action, mood, topic = location or last, gesture, feeling, tag
                break
        if scenes and scenes[-1]["action"] == "call" and match("she|he|asked|said|told", text):
            place, action, mood, topic = last, "call", "warm", "Family"
        if match("frustrated|hate|angry|mad|ridiculous|annoyed|exhausted", text):
            action, mood = "frustration", "frustrated"
        elif match("laugh(ed|ing)?|hilarious|funny|joke", text):
            action, mood = "laugh", "joy"
        elif match("sad|miss(ed)?|lonely|tired|scared", text):
            mood = "sad"
        elif match("lost|shocked|surprised|unbelievable", text):
            mood = "shock"
        if settings.get("place", "auto") != "auto":
            place = settings["place"]
        if settings.get("action", "auto") != "auto":
            action = settings["action"]
        if scenes:
            if (
                scenes[-1]["action"] == action
                and last == place
                and scenes[-1]["mood"] == mood
                and start - scenes[-1]["start"] < 4.8
            ):
                scenes[-1]["text"] += " " + text
                continue
            scenes[-1]["end"] = start
        scenes.append(
            dict(
                start=start,
                end=seconds,
                text=text,
                place=place,
                action=action,
                mood=mood,
                topic=topic,
                variant=len(scenes) % 4,
            )
        )
        last = place
    return scenes


def publish(scenes):
    story = " ".join(s["text"] for s in scenes)
    first = re.split(r"(?<=[.?!])\s+", story)[0]
    title = first if len(first) < 75 else first[:72].rsplit(" ", 1)[0] + "…"
    tags = Counter(s["topic"] for s in scenes if s["topic"])
    if "Tuition" in tags and "Budget" in tags:
        title = "My first tuition bill" if match("first tuition", story) else "What tuition costs me"
    elif "LifeAbroad" in tags and match("serbia", story) and match("america", story):
        title = "From Serbia to America"
    phrases = re.split(r"(?<=[.?!])\s+", story)
    desc = " ".join(phrases[:2])
    if len(desc) > 230:
        desc = desc[:228].rsplit(" ", 1)[0] + "…"
    return dict(
        title=title,
        description=desc,
        hashtags=["#" + x for x, _ in tags.most_common(4)] or ["#Storytime"],
    )
