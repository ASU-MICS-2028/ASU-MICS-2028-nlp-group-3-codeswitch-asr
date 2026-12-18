"""Scores: WER, CER, WER per language, WER at switch points.

We align reference and hypothesis words ourselves (Levenshtein alignment) so we know
which reference word each error belongs to. That lets us split errors by language
and count errors around language switches.

Error attribution:
- substitution / deletion -> the reference word it replaced or dropped
- insertion -> the reference word just before it (or the first word)
"""
import numpy as np

from ..text import fold_letters, words


def align(ref, hyp):
    """Return a list of (op, ref_index, hyp_index); op is 'ok', 'sub', 'del' or 'ins'."""
    n, m = len(ref), len(hyp)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
    ops, i, j = [], n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i][j] == d[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]):
            ops.append(("ok" if ref[i - 1] == hyp[j - 1] else "sub", i - 1, j - 1))
            i, j = i - 1, j - 1
        elif i > 0 and d[i][j] == d[i - 1][j] + 1:
            ops.append(("del", i - 1, None))
            i -= 1
        else:
            ops.append(("ins", max(i - 1, 0), j - 1))
            j -= 1
    return list(reversed(ops))


def _prep(text, loose):
    w = words(text)
    return [fold_letters(x) for x in w] if loose else w


# English hesitations only: "eh", "ah", "em" are left alone because they can be Twi or Ga words.
FILLERS = {"err", "erhh", "erm", "uh", "um", "uhm", "hmm"}


def drop_fillers(text):
    """For a secondary score: our references transcribe hesitations, which Whisper never writes."""
    return " ".join(w for w in words(text) if w not in FILLERS)


def wer(refs, hyps, loose=False):
    """Corpus WER = total word errors / total reference words."""
    errors = total = 0
    for r, h in zip(refs, hyps):
        rw, hw = _prep(r, loose), _prep(h, loose)
        errors += sum(op != "ok" for op, _, _ in align(rw, hw))
        total += len(rw)
    return errors / max(total, 1)


def _clip_counts(refs, hyps, loose=False):
    """Per-clip (errors, reference words) as numpy arrays."""
    e, t = [], []
    for r, h in zip(refs, hyps):
        rw, hw = _prep(r, loose), _prep(h, loose)
        e.append(sum(op != "ok" for op, _, _ in align(rw, hw)))
        t.append(len(rw))
    return np.array(e), np.array(t)


def _resample(n_clips, n, seed):
    return np.random.default_rng(seed).integers(0, n_clips, size=(n, n_clips))


def wer_ci(refs, hyps, n=1000, seed=0, loose=False):
    """95% bootstrap CI of corpus WER, resampling clips with replacement. Returns (low, high)."""
    e, t = _clip_counts(refs, hyps, loose)
    idx = _resample(len(e), n, seed)
    w = e[idx].sum(1) / np.maximum(t[idx].sum(1), 1)
    return float(np.percentile(w, 2.5)), float(np.percentile(w, 97.5))


def paired_bootstrap(refs, hyps_a, hyps_b, n=1000, seed=0):
    """Fraction of clip resamples where system b has lower WER than system a."""
    ea, t = _clip_counts(refs, hyps_a)
    eb, _ = _clip_counts(refs, hyps_b)
    idx = _resample(len(t), n, seed)
    return float(np.mean(eb[idx].sum(1) < ea[idx].sum(1)))  # same denominators, so compare errors


def cer(refs, hyps, loose=False):
    errors = total = 0
    for r, h in zip(refs, hyps):
        rc = list(" ".join(_prep(r, loose)))
        hc = list(" ".join(_prep(h, loose)))
        errors += sum(op != "ok" for op, _, _ in align(rc, hc))
        total += len(rc)
    return errors / max(total, 1)


def errors_by_word(ref_words, hyp_words):
    """Number of errors charged to each reference word."""
    charged = [0] * len(ref_words)
    for op, i, _ in align(ref_words, hyp_words):
        if op != "ok" and ref_words:
            charged[min(i, len(ref_words) - 1)] += 1
    return charged


def wer_by_language(refs, hyps, ref_tags, loose=False):
    """ref_tags[k] = language of each reference word in utterance k (e.g. from the tagger).
    Returns {language: WER over that language's reference words}."""
    errs, tots = {}, {}
    for r, h, tags in zip(refs, hyps, ref_tags):
        rw, hw = _prep(r, loose), _prep(h, loose)
        for lang, e in zip(tags, errors_by_word(rw, hw)):
            errs[lang] = errs.get(lang, 0) + e
            tots[lang] = tots.get(lang, 0) + 1
    return {lang: errs[lang] / tots[lang] for lang in tots}


def switch_point_wer(refs, hyps, ref_tags, window=1, loose=False):
    """WER on reference words within `window` words of a language switch, and on all other words."""
    near_e = near_t = far_e = far_t = 0
    for r, h, tags in zip(refs, hyps, ref_tags):
        rw, hw = _prep(r, loose), _prep(h, loose)
        switches = {i for i in range(1, len(tags)) if tags[i] != tags[i - 1]}
        near = set()
        for s in switches:  # a switch sits between word s-1 and word s
            near.update(range(max(0, s - window), min(len(tags), s + window)))
        for idx, e in enumerate(errors_by_word(rw, hw)):
            if idx in near:
                near_e, near_t = near_e + e, near_t + 1
            else:
                far_e, far_t = far_e + e, far_t + 1
    return {"near_switch": near_e / max(near_t, 1), "away_from_switch": far_e / max(far_t, 1),
            "near_words": near_t, "away_words": far_t}
