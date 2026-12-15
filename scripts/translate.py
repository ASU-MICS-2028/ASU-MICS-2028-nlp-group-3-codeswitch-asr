"""Translate mixed transcripts into English with Meta's NLLB-200 (distilled 600M), and score with chrF.

    python scripts/translate.py --pred results/lora_ours_ee.jsonl --src ewe_Latn \
        --refs data/recordings/en-ee/english.csv --out results/translate_ee.jsonl

NLLB language codes: Twi = twi_Latn (Akan = aka_Latn), Ewe = ewe_Latn.
Check whether NLLB covers Ga before relying on it; if not, report Ga translation as future work.
--refs: CSV with columns id,english written by native speakers (for chrF).
"""
import argparse
import csv
import json

import sacrebleu
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer, pipeline

MODEL = "facebook/nllb-200-distilled-600M"


def main(a):
    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForSeq2SeqLM.from_pretrained(MODEL)
    translator = pipeline("translation", model=model, tokenizer=tok, src_lang=a.src, tgt_lang="eng_Latn",
                          max_length=256, device=0 if a.gpu else -1)
    with open(a.pred, encoding="utf-8") as f:
        rows = [json.loads(l) for l in f]
    outs = translator([r["hyp"] for r in rows], batch_size=8)
    for r, o in zip(rows, outs):
        r["english"] = o["translation_text"]
    with open(a.out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    if a.refs:
        with open(a.refs, encoding="utf-8") as f:
            ref = {int(x["id"]): x["english"] for x in csv.DictReader(f)}
        pairs = [(r["english"], ref[r["id"]]) for r in rows if r["id"] in ref]
        chrf = sacrebleu.corpus_chrf([p for p, _ in pairs], [[g for _, g in pairs]])
        print(f"chrF = {chrf.score:.1f} on {len(pairs)} sentences")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--pred", required=True)
    p.add_argument("--src", default="twi_Latn")
    p.add_argument("--refs")
    p.add_argument("--out", required=True)
    p.add_argument("--gpu", action="store_true")
    main(p.parse_args())
