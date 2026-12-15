"""Artificial mixing (backup if our own recordings fall short).

Join an English clip and an Ewe/Ga clip into one clip, with a short silence between,
and join their transcripts. This switches language only at the join, so it is an
easier test than real speech; report it as "artificial mixing".
"""
import random

import numpy as np

SR = 16_000


def join(clip_a, clip_b, pause_s=0.3):
    """clip = {"array": np.ndarray at 16 kHz, "text": str}. Returns the joined clip."""
    gap = np.zeros(int(pause_s * SR), dtype=np.float32)
    audio = np.concatenate([clip_a["array"].astype(np.float32), gap, clip_b["array"].astype(np.float32)])
    return {"array": audio, "text": f"{clip_a['text']} {clip_b['text']}"}


def make_pairs(english, local, n, seed=42, english_first=None):
    """Make n artificial mixed clips from two lists of clips."""
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        a, b = rng.choice(english), rng.choice(local)
        first = english_first if english_first is not None else rng.random() < 0.5
        out.append(join(a, b) if first else join(b, a))
    return out
