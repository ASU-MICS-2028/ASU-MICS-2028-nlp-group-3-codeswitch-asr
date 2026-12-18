"""Error analysis: which words go wrong, how, and how sure we can be of the differences.

Everything here works on reference/hypothesis strings, so it runs on a laptop with no GPU.
scripts/error_analysis.py turns these into a Markdown report.

- confusions(): the most common substitutions, deletions and insertions
- letter_variants(): substitutions that differ only by ɛ/e, ɔ/o etc. (spelling, not hearing)
- term_recall(): how often clinically important words (medicines, symptoms, numbers) come out right
- problems(): clips with no output, repetition loops, a missing tail, or all local letters lost
- bootstrap_ci() / paired_bootstrap(): confidence intervals, and whether system B really beats A
"""
import random
import re
from collections import Counter

from ..text import GHANAIAN_LETTERS, fold_letters, words
from .metrics import align

# Words a clinician cannot afford to lose. Taken from our recording sentences
# (docs/recording/sentences.csv) plus common Ghanaian clinic vocabulary.
MEDICAL_TERMS = {
    "allergies", "allergy", "antibiotics", "blood", "chest", "cough", "coughing", "diarrhoea", "diarrhea",
    "dizzy", "doctor", "drip", "examine", "fever", "headache", "hospital", "infection", "injection",
    "malaria", "medicine", "nurse", "pain", "paining", "paracetamol", "pharmacy", "pregnant", "pressure",
    "prescription", "sickness", "stomach", "sugar", "swallow", "swelling", "symptoms", "syrup", "tablet",
    "tablets", "temperature", "test", "throat", "typhoid", "urinate", "vomit", "vomited", "wound",
}

NUMBER_WORDS = {
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
    "twelve", "twenty", "thirty", "forty", "fifty", "hundred", "thousand", "once", "twice", "first",
    "second", "third", "half",
}

_DIGITS = re.compile(r"^\d+$")


def is_number(word):
    return bool(_DIGITS.match(word)) or word in NUMBER_WORDS


def _pairs(refs, hyps, loose=False):
    for r, h in zip(refs, hyps):
        rw, hw = words(r), words(h)
        if loose:
            rw, hw = [fold_letters(w) for w in rw], [fold_letters(w) for w in hw]
        yield rw, hw


def confusions(refs, hyps, loose=False):
    """Counters of substituted (ref, hyp) pairs, deleted ref words and inserted hyp words."""
    subs, dels, ins = Counter(), Counter(), Counter()
    for rw, hw in _pairs(refs, hyps, loose):
        for op, i, j in align(rw, hw):
            if op == "sub":
                subs[(rw[i], hw[j])] += 1
            elif op == "del":
                dels[rw[i]] += 1
            elif op == "ins":
                ins[hw[j]] += 1
    return subs, dels, ins


def letter_variants(subs):
    """Substitutions that vanish once ɛ->e, ɔ->o etc. are folded.

    Returns (variant_count, all_substitution_count, Counter of the variant pairs).
    These are spelling choices, not mishearing: the loose WER forgives them.
    """
    variants = Counter({pair: n for pair, n in subs.items() if fold_letters(pair[0]) == fold_letters(pair[1])})
    return sum(variants.values()), sum(subs.values()), variants


def term_recall(refs, hyps, is_term):
    """For reference words where is_term(word) is true: how many were recognised exactly.

    Returns {"total": n, "correct": k, "recall": k / n, "missed": Counter(word -> times missed)}.
    """
    total = correct = 0
    missed = Counter()
    for rw, hw in _pairs(refs, hyps):
        for op, i, _ in align(rw, hw):
            if op == "ins" or not is_term(rw[i]):
                continue
            total += 1
            if op == "ok":
                correct += 1
            else:
                missed[rw[i]] += 1
    return {"total": total, "correct": correct, "recall": correct / total if total else None, "missed": missed}


def repeats(hyp_words, n=3, times=3):
    """True if some n-word phrase appears `times` or more times in a row (a Whisper repetition loop)."""
    for size in range(1, n + 1):
        for start in range(len(hyp_words) - size * times + 1):
            chunk = hyp_words[start:start + size]
            if all(hyp_words[start + k * size:start + (k + 1) * size] == chunk for k in range(times)):
                return True
    return False


def missing_tail(rw, hw, tail=5):
    """True if the last `tail` reference words were all deleted: the output stops early.

    Typical when a clip is longer than Whisper's 30 s window or hits the token limit.
    """
    if len(rw) < tail * 2:
        return False
    deleted = {i for op, i, _ in align(rw, hw) if op == "del"}
    return all(i in deleted for i in range(len(rw) - tail, len(rw)))


def problems(refs, hyps):
    """Clip indexes for each kind of failure that is not ordinary mishearing."""
    found = {"empty": [], "repetition_loop": [], "missing_tail": [], "local_letters_lost": []}
    for k, (rw, hw) in enumerate(_pairs(refs, hyps)):
        if not hw:
            found["empty"].append(k)
            continue
        if repeats(hw):
            found["repetition_loop"].append(k)
        if missing_tail(rw, hw):
            found["missing_tail"].append(k)
        ref_local = sum(ch in GHANAIAN_LETTERS for w in rw for ch in w)
        hyp_local = sum(ch in GHANAIAN_LETTERS for w in hw for ch in w)
        if ref_local >= 2 and hyp_local == 0:
            found["local_letters_lost"].append(k)
    return found


def utterance_errors(refs, hyps, loose=False):
    """(errors, reference_words) for each clip: the unit the bootstrap resamples."""
    return [(sum(op != "ok" for op, _, _ in align(rw, hw)), len(rw)) for rw, hw in _pairs(refs, hyps, loose)]


def _wer_of(counts, idx):
    e = sum(counts[i][0] for i in idx)
    n = sum(counts[i][1] for i in idx)
    return e / max(n, 1)


def bootstrap_ci(refs, hyps, n=1000, level=0.95, seed=0, loose=False):
    """Corpus WER and a bootstrap confidence interval, resampling whole clips."""
    counts = utterance_errors(refs, hyps, loose)
    rng = random.Random(seed)
    m = len(counts)
    samples = sorted(_wer_of(counts, [rng.randrange(m) for _ in range(m)]) for _ in range(n))
    lo = samples[int((1 - level) / 2 * n)]
    hi = samples[min(n - 1, int((1 + level) / 2 * n))]
    return {"wer": _wer_of(counts, range(m)), "low": lo, "high": hi, "level": level}


def paired_bootstrap(refs, hyps_a, hyps_b, n=1000, seed=0, loose=False):
    """Is system B better than system A on the same clips? (Koehn, 2004)

    Resamples clips with replacement and counts how often B's WER is not lower than A's.
    That share is the p-value: below 0.05, B's improvement is unlikely to be luck.
    """
    a = utterance_errors(refs, hyps_a, loose)
    b = utterance_errors(refs, hyps_b, loose)
    rng = random.Random(seed)
    m = len(a)
    not_better = 0
    for _ in range(n):
        idx = [rng.randrange(m) for _ in range(m)]
        if _wer_of(b, idx) >= _wer_of(a, idx):
            not_better += 1
    return {"wer_a": _wer_of(a, range(m)), "wer_b": _wer_of(b, range(m)), "p_value": not_better / n}


def show_alignment(ref, hyp, tags=None, center=None, span=None):
    """Three aligned lines (REF, HYP and an error marker row) for the report, plus tags if given.

    S = substitution, D = deletion, I = insertion; '*' fills the gap left by a D or I.
    center/span: show only reference words center-span .. center+span-1 (long clips); '…' marks a cut.
    """
    rw, hw = words(ref), words(hyp)
    ops = align(rw, hw)
    cut_left = cut_right = False
    if center is not None and span is not None:
        lo, hi = max(0, center - span), center + span
        cut_left, cut_right = lo > 0, hi < len(rw)
        ops = [o for o in ops if lo <= o[1] < hi]
    top, bottom, mark, lang = [], [], [], []
    for op, i, j in ops:
        r = rw[i] if op != "ins" else "*"
        h = hw[j] if op != "del" else "*"
        width = max(len(r), len(h), 2)
        top.append(r.ljust(width))
        bottom.append(h.ljust(width))
        mark.append({"ok": "", "sub": "S", "del": "D", "ins": "I"}[op].ljust(width))
        if tags is not None:
            lang.append((tags[i] if op != "ins" else "").ljust(width))
    rows = [top, bottom, mark] + ([lang] if tags is not None else [])
    for row, fill in zip(rows, ("…", "…", " ", " ")):
        if cut_left:
            row.insert(0, fill)
        if cut_right:
            row.append(fill)
    labels = ["REF  ", "HYP  ", "     ", "LANG "]
    return "\n".join((label + " ".join(row)).rstrip() for label, row in zip(labels, rows))
