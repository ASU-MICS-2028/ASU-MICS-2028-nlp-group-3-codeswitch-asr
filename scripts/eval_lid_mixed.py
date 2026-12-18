"""Check the character n-gram language tagger on code-switched (mixed) sentences.

The gold file is a TSV with columns row, token, gold (lines starting with # are notes).
Prints word accuracy (overall and per gold language) and how well the tagger finds
switch points (a switch is a word whose tag differs from the word before it).

    python scripts/eval_lid_mixed.py --gold docs/gold/kasa_test60_tags.tsv --pair en-tw
    python scripts/eval_lid_mixed.py --gold data/gold/en-ga_tags.tsv --pair en-ga --switch_penalty 1
"""
import argparse
import csv
import json
from collections import Counter

from csasr.lid.char_ngram import CharNgramTagger, languages_for


def switches(tags):
    return {i for i in range(1, len(tags)) if tags[i] != tags[i - 1]}


def evaluate(tagger, sentences, pair):
    """sentences: list of (tokens, gold tags). Returns a dict of scores."""
    ok, total = Counter(), Counter()
    tp = n_pred = n_gold = 0
    for tokens, gold in sentences:
        pred = tagger.tag(tokens, languages_for(pair))
        for p, g in zip(pred, gold):
            total[g] += 1
            ok[g] += p == g
        ps, gs = switches(pred), switches(gold)
        tp, n_pred, n_gold = tp + len(ps & gs), n_pred + len(ps), n_gold + len(gs)
    prec, rec = tp / max(n_pred, 1), tp / max(n_gold, 1)
    return {"accuracy": sum(ok.values()) / sum(total.values()), "words": sum(total.values()),
            "per_language": {g: ok[g] / total[g] for g in total},
            "switch_precision": prec, "switch_recall": rec,
            "switch_f1": 2 * prec * rec / max(prec + rec, 1e-9), "gold_switches": n_gold}


def main(a):
    tagger = CharNgramTagger.load(a.lid)
    if a.switch_penalty is not None:
        tagger.switch_penalty = a.switch_penalty
    rows = {}
    with open(a.gold, encoding="utf-8") as f:
        for r in csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t"):
            rows.setdefault(r["row"], ([], []))
            rows[r["row"]][0].append(r["token"])
            rows[r["row"]][1].append(r["gold"])
    res = evaluate(tagger, list(rows.values()), a.pair)
    res.update(gold=a.gold, pair=a.pair, switch_penalty=tagger.switch_penalty, sentences=len(rows))
    print(f"{a.pair} ({len(rows)} sentences, {res['words']} words, switch_penalty {tagger.switch_penalty})")
    print(f"  word accuracy {res['accuracy']:.3f}  " +
          "  ".join(f"{g} {v:.3f}" for g, v in sorted(res["per_language"].items())))
    print(f"  switch points ({res['gold_switches']} gold): P {res['switch_precision']:.3f} "
          f"R {res['switch_recall']:.3f} F1 {res['switch_f1']:.3f}")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--gold", required=True)
    p.add_argument("--pair", required=True, help="en-tw or en-ga")
    p.add_argument("--lid", default="results/lid.json")
    p.add_argument("--switch_penalty", type=float, default=None, help="override the saved value")
    p.add_argument("--out")
    main(p.parse_args())
