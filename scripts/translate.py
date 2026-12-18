"""Translate mixed transcripts into English and score with chrF (--lid: only the local-language spans).

    python scripts/translate.py --pred results/lora_ours_ga.jsonl --lang gaa \
        --refs data/recordings/en-ga/transcripts.csv --out results/translate_lora_ours_ga.jsonl --gpu

Twi and Ewe use Meta's NLLB-200 (distilled 600M); NLLB has no Ga, so Ga uses OPUS-MT (see csasr/mt.py).
--refs: CSV with an `english` column written by native speakers, one row per clip in the same order
as the predictions (our transcripts.csv), for chrF.
"""
import argparse
import csv
import json

import sacrebleu

from csasr.lid.char_ngram import CharNgramTagger
from csasr.mt import Translator, translate_mixed


def main(a):
    with open(a.pred, encoding="utf-8") as f:
        rows = [json.loads(l) for l in f]
    translator = Translator(a.lang, "cuda" if a.gpu else "cpu")
    if a.lid:  # translate only the local-language stretches, keep English words (see csasr/mt.py)
        tagger = CharNgramTagger.load(a.lid)
        english = [translate_mixed(translator, r["hyp"], tagger, r["lang"]) for r in rows]
    else:
        english = translator([r["hyp"] for r in rows])
    for r, e in zip(rows, english):
        r["english"] = e
    with open(a.out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    if a.refs:
        with open(a.refs, encoding="utf-8-sig") as f:
            ref = [x["english"] for x in csv.DictReader(f)]
        pairs = [(r["english"], ref[r["id"]]) for r in rows if r["id"] < len(ref)]
        chrf = sacrebleu.corpus_chrf([p for p, _ in pairs], [[g for _, g in pairs]])
        print(f"chrF = {chrf.score:.1f} on {len(pairs)} sentences")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--pred", required=True)
    p.add_argument("--lang", choices=["tw", "ee", "gaa"], default="tw", help="the local language in the mix")
    p.add_argument("--refs")
    p.add_argument("--out", required=True)
    p.add_argument("--lid", help="tagger (results/lid.json): translate local-language spans only")
    p.add_argument("--gpu", action="store_true")
    main(p.parse_args())
