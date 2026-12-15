"""Train the character n-gram language tagger and check it on held-out sentences.

Text for each language (one sentence per line) goes in data/text/<lang>.txt:
    en.txt  - English (e.g. the English words of KasaSpeech, or any English text)
    tw.txt  - Twi   (WAXAL Akan / Financial Inclusion Twi transcripts)
    ee.txt  - Ewe   (WAXAL Ewe transcripts)
    gaa.txt - Ga    (Financial Inclusion Ga transcripts)
scripts/export_text.py writes these files from the datasets.

    python scripts/build_lid.py --text_dir data/text --out results/lid.json
"""
import argparse
import os
import random

from csasr.lid.char_ngram import CharNgramTagger
from csasr.text import words


def main(a):
    train, held = {}, {}
    for name in sorted(os.listdir(a.text_dir)):
        if not name.endswith(".txt"):
            continue
        lang = name[:-4]
        with open(os.path.join(a.text_dir, name), encoding="utf-8") as f:
            lines = [l.strip() for l in f if l.strip()]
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
