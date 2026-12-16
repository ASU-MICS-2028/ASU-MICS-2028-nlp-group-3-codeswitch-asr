"""Train the character n-gram language tagger and check it on held-out sentences.

Text for each language (one sentence per line) goes in data/text/<lang>.txt:
    en.txt  - English (e.g. the English words of KasaSpeech, or any English text)
    tw.txt  - Twi   (WAXAL Akan / Financial Inclusion Twi transcripts)
    ee.txt  - Ewe   (WAXAL Ewe transcripts)
    gaa.txt - Ga    (Financial Inclusion Ga transcripts)
scripts/export_text.py writes tw/ee/gaa and scripts/export_english.py writes en.txt.
Other files (mixed_en_tw.txt) are ignored, and repeated sentences are counted once.

    python scripts/build_lid.py --text_dir data/text --out results/lid.json
"""
import argparse
import os
import random

from csasr.lid.char_ngram import CharNgramTagger
from csasr.text import words

LANGUAGES = ("en", "tw", "ee", "gaa")


def main(a):
    train, held = {}, {}
    for lang in LANGUAGES:
        path = os.path.join(a.text_dir, f"{lang}.txt")
        if not os.path.exists(path):
            print(f"WARNING: no {path}, the tagger will not know '{lang}'")
            continue
        with open(path, encoding="utf-8") as f:
            # compare cleaned text, so a test sentence cannot also be in training
            lines = list(dict.fromkeys(" ".join(words(l)) for l in f))
        lines = [l for l in lines if l]
        random.Random(0).shuffle(lines)
        cut = max(1, len(lines) // 10)
        held[lang], train[lang] = lines[:cut], lines[cut:]
        print(f"{lang}: {len(train[lang])} train lines, {len(held[lang])} held-out lines")

    tagger = CharNgramTagger.train(train, n_max=a.n_max, switch_penalty=a.switch_penalty)
    tagger.save(a.out)

    # Word-level accuracy on held-out single-language sentences
    for lang, lines in held.items():
        ok = total = 0
        for line in lines:
            tags = tagger.tag(words(line))
            ok += sum(t == lang for t in tags)
            total += len(tags)
        print(f"held-out accuracy {lang}: {ok / max(total, 1):.3f} ({total} words)")
    print("saved", a.out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--text_dir", default="data/text")
    p.add_argument("--out", default="results/lid.json")
    p.add_argument("--n_max", type=int, default=3)
    p.add_argument("--switch_penalty", type=float, default=2.0)
    main(p.parse_args())
