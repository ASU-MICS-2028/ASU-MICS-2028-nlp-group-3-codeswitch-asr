"""Score transcription outputs: WER/CER, per language, at switch points, with and without the LM.

    python scripts/evaluate.py --pred results/lora_kasa.jsonl --lid results/lid.json \
        --lm results/lm.json --tune_on results/lora_kasa_dev.jsonl --out results/lora_kasa_scores.json

- Reference words are tagged with the character n-gram tagger (results/lid.json) to get their language.
- Strict scores keep ɛ/ɔ etc.; loose scores fold them to e/o (see ethics: spelling variation).
- If --lm is given, alpha/beta are tuned on --tune_on (a dev-set prediction file) and the
  rescored WER is reported next to the plain WER.
"""
import argparse
import json

from csasr.eval.metrics import drop_fillers, cer, switch_point_wer, wer, wer_by_language, wer_ci
from csasr.lid.char_ngram import CharNgramTagger, languages_for
from csasr.lm.ngram import TrigramLM, rescore
from csasr.text import words


def read(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f]


def tune(rows, lm):
    best = (None, 9.9)
    for alpha in (0.0, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.3, 1.0):  # Whisper scores are per-token, the LM's per-sentence
        for beta in (0.0, 0.01, 0.05, 0.2, 0.5):
            hyps = [rescore(r["nbest"], lm, alpha, beta) for r in rows]
            score = wer([r["ref"] for r in rows], hyps)
            if score < best[1]:
                best = ((alpha, beta), score)
    return best[0]


def scores(refs, hyps, tags):
    return {"wer": wer(refs, hyps), "cer": cer(refs, hyps), "wer_loose": wer(refs, hyps, loose=True),
            "wer_by_language": wer_by_language(refs, hyps, tags),
            "switch_points": switch_point_wer(refs, hyps, tags), "wer_ci95": list(wer_ci(refs, hyps)),
            "wer_no_fillers": wer([drop_fillers(r) for r in refs], [drop_fillers(h) for h in hyps])}


def main(a):
    rows = read(a.pred)
    refs = [r["ref"] for r in rows]
    hyps = [r["hyp"] for r in rows]
    tagger = CharNgramTagger.load(a.lid) if a.lid else None
    tags = [tagger.tag(words(r["ref"]), languages_for(r["lang"]) if r.get("lang") else None)
            if tagger else ["?"] * len(words(r["ref"])) for r in rows]

    report = {"file": a.pred, "clips": len(rows), "plain": scores(refs, hyps, tags)}
    if a.lm:
        lm = TrigramLM.load(a.lm)
        alpha, beta = tune(read(a.tune_on), lm) if a.tune_on else (a.alpha, a.beta)
        rescored = [rescore(r["nbest"], lm, alpha, beta) for r in rows]
        report["with_lm"] = {"alpha": alpha, "beta": beta, **scores(refs, rescored, tags)}

    print(json.dumps(report, indent=2, ensure_ascii=False))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--pred", required=True)
    p.add_argument("--lid")
    p.add_argument("--lm")
    p.add_argument("--tune_on")
    p.add_argument("--alpha", type=float, default=0.3)
    p.add_argument("--beta", type=float, default=0.5)
    p.add_argument("--out")
    main(p.parse_args())
