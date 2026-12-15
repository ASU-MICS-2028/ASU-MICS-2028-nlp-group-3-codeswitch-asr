"""Build the word n-gram language model from the text files.

Trained on mixed English-Twi text (KasaSpeech transcripts) plus Twi, Ewe, Ga and English text,
because the Tunisian Arabic study found code-switched LM text helps most.

    python scripts/build_lm.py --text_dir data/text --out results/lm.json

KenLM option (faster, if it installs):  lmplz -o 3 < data/text/all.txt > results/lm.arpa
"""
import argparse
import os

from csasr.lm.ngram import TrigramLM


def main(a):
    lines = []
    for name in sorted(os.listdir(a.text_dir)):
        if name.endswith(".txt"):
            with open(os.path.join(a.text_dir, name), encoding="utf-8") as f:
                part = [l.strip() for l in f if l.strip()]
            print(f"{name}: {len(part)} lines")
            lines += part
    lm = TrigramLM.train(lines)
    lm.save(a.out)
    print("saved", a.out, "vocabulary", len(lm.uni))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--text_dir", default="data/text")
    p.add_argument("--out", default="results/lm.json")
    main(p.parse_args())
