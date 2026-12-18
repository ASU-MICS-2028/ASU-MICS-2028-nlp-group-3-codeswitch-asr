"""Error analysis for one predictions file, written as a Markdown report (no GPU needed).

    python scripts/error_analysis.py --pred results/base_kasa.jsonl --lid results/lid.json \
        --out results/base_kasa_errors.md
    python scripts/error_analysis.py --pred results/lora_kasa.jsonl --lid results/lid.json \
        --compare results/base_kasa.jsonl --out results/lora_kasa_errors.md

Input: the JSONL from scripts/transcribe.py ({"id", "lang", "ref", "hyp", ...} per line).
--compare: another system's predictions on the same clips; adds a paired bootstrap test.
Also writes a .json next to --out with the headline numbers, for scripts/make_tables.py.
"""
import argparse
import json
import os

from csasr.eval.errors import (MEDICAL_TERMS, bootstrap_ci, confusions, is_number, letter_variants,
                               paired_bootstrap, problems, show_alignment, term_recall, utterance_errors)
from csasr.eval.metrics import errors_by_word
from csasr.text import words


def read(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def pct(x):
    return "–" if x is None else f"{100 * x:.1f}"


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def code(text):
    return "```text\n" + text + "\n```"


def tag_refs(rows, lid_path):
    if not lid_path:
        return None
    from csasr.lid.char_ngram import CharNgramTagger, languages_for
    tagger = CharNgramTagger.load(lid_path)
    return [tagger.tag(words(r["ref"]), languages_for(r["lang"]) if r.get("lang") else None) for r in rows]


SPAN = 6  # words shown either side of the point of interest in long clips


def densest(ref, hyp, span=SPAN):
    """Centre of the stretch of 2*span reference words with the most errors (where to crop an example)."""
    charged = errors_by_word(words(ref), words(hyp))
    if len(charged) <= 2 * span:
        return None
    sums = [sum(charged[max(0, c - span):c + span]) for c in range(len(charged))]
    return max(range(len(charged)), key=sums.__getitem__)


def example(ref, hyp, tags=None, center=None):
    if center is None:
        center = densest(ref, hyp)
    if center is None:
        return code(show_alignment(ref, hyp, tags))
    return code(show_alignment(ref, hyp, tags, center=center, span=SPAN))


def switch_examples(refs, hyps, tags, k, skip=()):
    """(clip, switch position) for the clips with the most errors on the two words either side of one switch."""
    scored = []
    for idx, (r, h, t) in enumerate(zip(refs, hyps, tags)):
        if idx in skip:
            continue
        charged = errors_by_word(words(r), words(h))
        for s in range(1, len(t)):
            if t[s] != t[s - 1]:
                scored.append((charged[s - 1] + charged[s], idx, s))
    picked, seen = [], set()
    for n, idx, s in sorted(scored, reverse=True):
        if n > 0 and idx not in seen:
            picked.append((idx, s))
            seen.add(idx)
        if len(picked) == k:
            break
    return picked


def errors_by_language(refs, hyps, tags):
    """Per language: reference words, and how many were substituted / deleted / followed by insertions."""
    from csasr.eval.metrics import align
    out = {}
    for r, h, t in zip(refs, hyps, tags):
        rw, hw = words(r), words(h)
        for op, i, _ in align(rw, hw):
            if not rw:
                continue
            lang = t[min(i, len(t) - 1)]
            d = out.setdefault(lang, {"words": 0, "sub": 0, "del": 0, "ins": 0})
            if op != "ins":
                d["words"] += 1
            if op != "ok":
                d[op] += 1
    return out


def main(a):
    rows = read(a.pred)
    refs = [r["ref"] for r in rows]
    hyps = [r["hyp"] for r in rows]
    tags = tag_refs(rows, a.lid)
    name = os.path.basename(a.pred)
    md, summary = [f"# Error analysis: `{name}`", ""], {"file": a.pred, "clips": len(rows)}

    # 1. Headline numbers with confidence intervals
    strict = bootstrap_ci(refs, hyps, n=a.boot)
    loose = bootstrap_ci(refs, hyps, n=a.boot, loose=True)
    summary.update(wer=strict["wer"], wer_ci=[strict["low"], strict["high"]],
                   wer_loose=loose["wer"], wer_loose_ci=[loose["low"], loose["high"]])
    ref_words = sum(n for _, n in utterance_errors(refs, hyps))
    md += ["## Summary", "",
           f"{len(rows)} clips, {ref_words} reference words. 95% intervals from {a.boot} bootstrap resamples of clips.", "",
           table(["Score", "WER %", "95% interval"],
                 [["Strict (ɛ, ɔ kept)", pct(strict["wer"]), f"{pct(strict['low'])} to {pct(strict['high'])}"],
                  ["Loose (ɛ→e, ɔ→o)", pct(loose["wer"]), f"{pct(loose['low'])} to {pct(loose['high'])}"]]), ""]

    # 2. Comparison with another system on the same clips
    if a.compare:
        other = read(a.compare)
        if [r["ref"] for r in other] != refs:
            raise SystemExit(f"{a.compare} does not hold the same clips in the same order as {a.pred}")
        test = paired_bootstrap(refs, [r["hyp"] for r in other], hyps, n=a.boot)
        summary["compare"] = {"file": a.compare, **test}
        verdict = ("unlikely to be chance (p < 0.05)" if test["p_value"] < 0.05
                   else "could be chance (p ≥ 0.05)")
        md += ["## Compared with " + f"`{os.path.basename(a.compare)}`", "",
               f"WER {pct(test['wer_a'])} → {pct(test['wer_b'])}. Paired bootstrap (Koehn, 2004): "
               f"p = {test['p_value']:.3f}, so the difference is {verdict}.", ""]

    # 3. Failures that are not ordinary mishearing
    found = problems(refs, hyps)
    summary["problems"] = {k: len(v) for k, v in found.items()}
    labels = {"empty": "No output at all",
              "repetition_loop": "Repetition loop (same phrase 3+ times in a row)",
              "missing_tail": "Output stops early (last 5 reference words all missing)",
              "local_letters_lost": "No ɛ/ɔ/ɖ/ƒ/ŋ/ʋ/ɣ in the output although the reference has them"}
    md += ["## Kinds of failure", "",
           table(["Failure", "Clips", "%", "Example clip ids"],
                 [[labels[k], len(v), pct(len(v) / max(len(rows), 1)),
                   ", ".join(str(rows[i].get("id", i)) for i in v[:5])] for k, v in found.items()]), ""]
    for kind in ("repetition_loop", "missing_tail", "local_letters_lost"):
        if found[kind]:
            i = found[kind][0]
            center = len(words(refs[i])) - 3 if kind == "missing_tail" else None
            md += [f"Example ({labels[kind].split(' (')[0].lower()}), clip {rows[i].get('id', i)}:", "",
                   example(refs[i], hyps[i], center=center), ""]

    # 4. Spelling variants vs real mishearing
    subs, dels, ins = confusions(refs, hyps)
    n_var, n_sub, variants = letter_variants(subs)
    summary["letter_variant_share"] = n_var / n_sub if n_sub else None
    md += ["## Spelling variants", "",
           f"{n_var} of {n_sub} substitutions ({pct(n_var / n_sub if n_sub else None)}%) differ only by "
           "ɛ/e, ɔ/o or another special letter: a spelling choice, not a mishearing. The loose WER forgives these.", ""]
    if variants:
        md += [table(["Reference", "Output", "Times"], [[r, h, n] for (r, h), n in variants.most_common(a.top)]), ""]

    # 5. Clinically important words
    med = term_recall(refs, hyps, lambda w: w in MEDICAL_TERMS)
    num = term_recall(refs, hyps, is_number)
    summary["medical_recall"], summary["number_recall"] = med["recall"], num["recall"]
    md += ["## Medical words and numbers", "",
           "Recall = share of these reference words that come out exactly right. "
           "A missed drug name or dose is worse than a missed filler word.", "",
           table(["Word group", "In references", "Correct", "Recall %", "Most missed"],
                 [[g, d["total"], d["correct"], pct(d["recall"]),
                   ", ".join(f"{w} ({n})" for w, n in d["missed"].most_common(5))]
                  for g, d in (("Medical words", med), ("Numbers", num))]), ""]

    # 6. Most common errors
    md += ["## Most common errors", "",
           "**Substitutions** (reference → output)", "",
           table(["Reference", "Output", "Times"], [[r, h, n] for (r, h), n in subs.most_common(a.top)]), "",
           "**Deleted words**", "", table(["Word", "Times"], dels.most_common(a.top)), "",
           "**Inserted words**", "", table(["Word", "Times"], ins.most_common(a.top)), ""]

    # 7. By language and at switch points (needs the tagger)
    if tags is not None:
        by_lang = errors_by_language(refs, hyps, tags)
        summary["errors_by_language"] = by_lang
        md += ["## Errors by language of the reference word", "",
               "Insertions are charged to the reference word just before them.", "",
               table(["Language", "Words", "Substituted %", "Deleted %", "Insertions per 100 words", "WER %"],
                     [[lang, d["words"], pct(d["sub"] / d["words"]), pct(d["del"] / d["words"]),
                       pct(d["ins"] / d["words"]), pct((d["sub"] + d["del"] + d["ins"]) / d["words"])]
                      for lang, d in sorted(by_lang.items()) if d["words"]]), ""]
        examples = switch_examples(refs, hyps, tags, a.examples, skip=set(found["repetition_loop"]))
        if examples:
            md += ["## Errors at language switches", "",
                   "Clips with the most errors on the two words either side of a switch, leaving out repetition loops "
                   f"(long clips cut to {SPAN} words either side).", ""]
            for i, s in examples:
                md += [f"Clip {rows[i].get('id', i)}:", "", example(refs[i], hyps[i], tags[i], center=s), ""]

    # 8. Worst clips
    per_clip = utterance_errors(refs, hyps)
    worst = sorted(range(len(rows)), key=lambda i: per_clip[i][0] / max(per_clip[i][1], 1), reverse=True)
    md += ["## Worst clips", ""]
    for i in worst[:a.examples]:
        e, n = per_clip[i]
        md += [f"Clip {rows[i].get('id', i)}: {e} errors / {n} words", "", example(refs[i], hyps[i]), ""]

    text = "\n".join(md)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
        with open(os.path.splitext(a.out)[0] + ".json", "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        print(f"wrote {a.out}")
    else:
        print(text)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--pred", required=True)
    p.add_argument("--lid", help="results/lid.json, for errors by language and at switch points")
    p.add_argument("--compare", help="another system's predictions on the same clips")
    p.add_argument("--out", help="Markdown file; prints to the screen if left out")
    p.add_argument("--top", type=int, default=15, help="rows in each 'most common' table")
    p.add_argument("--examples", type=int, default=5, help="aligned example clips per section")
    p.add_argument("--boot", type=int, default=1000, help="bootstrap resamples")
    main(p.parse_args())
