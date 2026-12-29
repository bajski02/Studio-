"""Acting controls. Local time cues the action, absolute time keeps a single
breath, blink and eye line across narration edits. No audio drives the skull.
"""

from math import sin
import numpy as np

MOVES = (
    "present",
    "idle",
    "explain",
    "emphasize",
    "nod",
    "shake head",
    "double take",
    "lean in",
    "shrug",
    "look down",
    "look up",
    "laugh",
    "sigh",
    "show bag",
    "offer",
    "question",
    "count in",
    "listen",
)

# Lip corner lift, resting aperture, asymmetry, both lid heights, both brow
# lifts, then inner brow angles. The far eye is foreshortened in this pose.
_POSES = {
    "warm": (0.76, 0, -0.18, 1.11, 1.09, 3, 2, 0, 0),
    "neutral": (0.08, 0, 0, 1.13, 1.12, -2, -1, -1, -1),
    "pleased": (0.97, 0.18, -0.1, 0.88, 0.88, 4, 3, 1, 0),
    "grin": (1, 0.46, -0.12, 0.96, 0.96, 5, 4, -1, 0),
    "joy": (1, 0.91, 0, 0.9, 0.96, 8, 9, 0, 0),
    "amused": (0.93, 0.27, 0.46, 0.79, 0.91, 8, -1, -2, -1),
    "smug": (0.56, 0, 0.85, 0.67, 0.84, 9, -5, 4, -3),
    "skeptical": (0.03, 0, -0.61, 0.86, 0.58, 13, -7, 6, -6),
    "confused": (-0.24, 0.1, 0.51, 1.25, 0.85, -3, 11, -6, 6),
    "deadpan": (-0.04, 0, 0, 0.67, 0.67, -3, -3, 0, 0),
    "unimpressed": (-0.28, 0, 0.51, 0.5, 0.58, -6, 0, -1, 3),
    "curious": (0.28, 0.08, 0.04, 1.32, 1.29, 12, 5, 3, 1),
    "surprised": (0.03, 0.38, 0, 1.64, 1.65, 15, 14, 3, 3),
    "shock": (-0.14, 0.72, 0, 1.84, 1.86, 17, 17, 3, 3),
    "worried": (-0.39, 0.07, -0.1, 1.28, 1.25, 1, 1, 16, 16),
    "sad": (-0.7, 0, 0.01, 0.83, 0.86, -1, -2, 17, 17),
    "disappointed": (-0.48, 0, -0.3, 0.65, 0.69, -4, -4, 9, 9),
    "frustrated": (-0.35, 0.15, 0.37, 0.8, 0.8, -3, -4, -11, -10),
    "angry": (-0.56, 0, 0, 1, 1, -4, -4, -15, -15),
    "focused": (0, 0, -0.1, 0.88, 0.88, -2, -1, -8, -8),
    "relieved": (0.68, 0.08, -0.09, 0.63, 0.65, 4, 4, 9, 9),
    "embarrassed": (0.46, 0.13, 0.58, 0.82, 0.98, 1, 2, 12, 7),
    "wink": (0.83, 0, 0.62, 1, 0.97, 0, 9, -3, 1),
    "suspicious": (-0.1, 0, -0.36, 0.57, 0.72, -6, 2, -8, -5),
}
EMOTIONS = tuple(_POSES)


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def beat(t, *keys):
    """An animator's timed breakdowns with eased holds at the extremes."""
    t0, v0 = 0.0, 0.0
    for t1, v1 in keys:
        if t < t1:
            return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0))
        t0, v0 = t1, v1
    return v0


def gesture(move, t):
    # Ribcage lean, shoulder rise, neck rotation, head slide, head drop,
    # forearm, wrist, eye-line x/y and eyebrow accent. Angles in degrees.
    a = b = r = x = y = e = w = g = h = k = 0.0
    p = beat(t, (0.10, -0.13), (0.37, 1), (0.62, 0.81), (1.32, 0))
    hold = beat(t, (0.08, 0), (0.48, 1), (0.76, 0.92), (1.9, 0.78))
    if move == "present":
        e = -6 * p
        w = -4 * beat(t - 0.08, (0.35, 1), (0.99, 0))
        k = 3 * p
    elif move == "explain":
        q = beat(t, (0.13, -0.22), (0.42, 1), (0.77, 0.11), (1.04, 0.67), (1.64, 0))
        e = -10 * q
        w = 4 * p - 5 * q
        a = 0.68 * q
        r = -1.8 * p
        k = 5 * q
    elif move == "emphasize":
        q = beat(t, (0.18, -0.43), (0.36, 1), (0.57, 0.22), (0.96, 0))
        a = 1.15 * q
        r = 3.3 * q
        y = 4 * q
        e = 8 * q
        w = 4 * q
        k = -5 * q
    elif move == "nod":
        q = beat(t, (0.14, -0.25), (0.34, 1), (0.58, -0.14), (0.84, 0))
        r = 5.4 * q
        y = 5 * q
        h = 0.21 * q
    elif move == "shake head":
        q = beat(t, (0.18, -0.74), (0.43, 1), (0.68, -0.63), (0.9, 0.33), (1.14, 0))
        x = q * 8
        r = q * 2.8
        g = -q * 0.67
    elif move == "double take":
        q = beat(t, (0.17, 0.69), (0.35, 0.17), (0.54, 1), (0.87, 0.78), (1.44, 0))
        x = -6 * q
        a = -1.1 * q
        r = -4.2 * q
        k = 9 * q
        e = 6 * q
        g = beat(t, (0.10, 1), (0.30, 0), (0.44, 1), (1, 1), (1.2, 0))
    elif move == "lean in":
        a = 1.9 * hold
        r = 1.9 * hold
        x = 6 * hold
        y = 5 * hold
        k = 4 * hold
    elif move == "shrug":
        b = 12 * p
        y = 7 * p
        r = -3 * p
        e = -10 * p
        w = 6 * p
        k = 7 * p
    elif move in ("look down", "look up", "show bag"):
        sign = -1 if move == "look up" else 1
        look = hold if move != "show bag" else p
        r = sign * 5.8 * look
        y = sign * 3 * look
        h = sign * min(1, look * 2)
        if move == "show bag":
            g = -0.56 * look
            e = 10 * look
            w = 4 * look
            a = 0.8 * look
    elif move == "laugh":
        q = beat(
            t,
            (0.19, 0.51),
            (0.31, 1),
            (0.45, 0.29),
            (0.58, 0.83),
            (0.72, 0.22),
            (0.85, 0.55),
            (1.25, 0),
        )
        r = -3 * p - 1.4 * q
        b = q * 7
        y = 3 * (1 - q) * p
        a = -0.86 * p
        e = -4 * p
        k = 4 * p
    elif move == "sigh":
        q = beat(t, (0.4, 1), (0.57, 0.85), (1.2, -0.58), (2, 0))
        b = 9 * q
        r = -4 * q
        y = -3 * q
        h = -0.46 * q
        e = -6 * q
    elif move == "offer":
        e = 7 * hold
        w = -8 * hold
        a = 1.4 * hold
        r = -2 * hold
        g = 0.85 * p
    elif move == "question":
        a = 0.7 * hold
        r = -4 * hold
        k = 6 * p
        e = -8 * hold
        w = -3 * p
    elif move == "count in":
        q = sum(beat(t - i, (0.15, 1), (0.39, 0)) for i in (0, 0.46, 0.92))
        e = 7 * q - 3 * p
        w = 3 * q
        r = 1.4 * q
        k = 2 * q
    elif move == "listen":
        r = -3.4 * hold
        x = 3 * hold
        a = 0.57 * hold
        g = 0.57 * hold
    elif move != "idle":
        raise ValueError(f"Unknown gesture {move!r}")
    return np.array((a, b, r, x, y, e, w, g, h, k))


def expression(name, t):
    q = np.array(_POSES[name], float)
    if name == "wink":
        wink = beat(t, (0.14, 0), (0.24, 1), (0.38, 1), (0.55, 0))
        q[3] *= 1 - wink
        q[5] -= 7 * wink
    return q


def sample(t, clock, move, emotion, intensity, previous_move, previous_emotion, previous_t):
    m = gesture(move, t)
    face = expression(emotion, t)
    if t < 0.32:
        blend = ease(t / 0.32)
        if previous_move:
            m = m * blend + gesture(previous_move, previous_t + t) * (1 - blend)
        if previous_emotion:
            face = face * blend + expression(previous_emotion, previous_t + t) * (1 - blend)
    phase = clock % 13.57
    breath = sin(1.62 * clock) + 0.2 * sin(3.24 * clock)
    m[:3] += [0.14 * sin(1.3 * clock), 1.95 * breath, 0.31 * sin(1.86 * clock)]
    m[5:7] += [0.56 * sin(1.47 * clock), 0.63 * sin(1.97 * clock)]
    m *= min(1.25, max(0, intensity))
    blink = 0
    for start in (1.91, 5.43, 5.78, 9.17, 12.08):
        blink += beat(phase - start, (0.076, 1), (0.105, 1), (0.23, 0))
    dart = beat(
        phase,
        (0.73, 0),
        (0.84, 0.47),
        (1.43, 0.47),
        (1.55, 0),
        (3.81, 0),
        (3.93, -0.38),
        (4.54, -0.38),
        (4.69, 0),
        (8.12, 0),
        (8.26, 0.56),
        (9.18, 0.56),
        (9.31, 0),
    )
    gaze = np.clip(m[7:9] + [dart * intensity, 0.09 * sin(2.05 * clock) * intensity], -1, 1)
    face[5:7] += m[9] + 0.85 * breath * intensity
    # Slightly lead the lids into a downward glance. A full blink still
    # wins, and a wink remains unilateral.
    face[3:5] *= 1 - 0.21 * gaze[1]
    return m[:7], face, blink, gaze
