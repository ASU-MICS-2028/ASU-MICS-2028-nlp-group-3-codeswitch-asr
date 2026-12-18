"""Score key complaint extraction on the patient sentences of our recordings: precision and recall of complaint labels.

    python scripts/eval_complaints.py --pred results/lora_ours_ga.jsonl --api http://127.0.0.1:8000
    python scripts/eval_complaints.py --refs                              # the reference transcripts instead
    python scripts/eval_complaints.py --pair en-tw --refs                 # Liza's English-Twi recordings
Gold: data/gold/<pair>_complaints.json (symptoms, red flags, medications). Runs the app's own /api/review.
"""
import argparse
import csv
import json
import urllib.request

KEEP = {"symptom", "red_flag", "medication"}


def labels(items):
    """'Medicine (tsofa)', 'Tablets', 'Drugs' all count as 'Medicine'."""
    out = set()
    for i in items:
        if i["category"] in KEEP:
            out.add("Medicine" if i["label"].startswith("Medicine") or i["label"] in {"Tablets", "Drugs", "Drug", "Tablet"} else i["label"])
    return out


def main(a):
    a.gold = a.gold or f"data/gold/{a.pair}_complaints.json"
    a.transcripts = a.transcripts or f"data/recordings/{a.pair}/transcripts.csv"
    gold = {int(k): set(v) for k, v in json.load(open(a.gold)).items() if not k.startswith("_")}
    if a.refs:
        texts = {i: r["transcript"] for i, r in enumerate(csv.DictReader(open(a.transcripts, encoding="utf-8-sig")))}
    else:
        texts = {r["id"]: r["hyp"] for r in map(json.loads, open(a.pred, encoding="utf-8"))}
    tp = fp = fn = 0
    for i, want in sorted(gold.items()):
        body = json.dumps({"transcript": texts[i], "pair": a.pair, "engine": a.engine}).encode()
        req = urllib.request.Request(f"{a.api}/api/review", body, {"content-type": "application/json"})
        got = labels(json.load(urllib.request.urlopen(req))["complaints"])
        tp, fp, fn = tp + len(got & want), fp + len(got - want), fn + len(want - got)
        if a.verbose:
            print(i, "missed", sorted(want - got), "extra", sorted(got - want))
    p, r = tp / max(tp + fp, 1), tp / max(tp + fn, 1)
    print(f"{a.engine} on {'reference transcripts' if a.refs else a.pred}: precision {p:.2f}  recall {r:.2f}  "
          f"F1 {2 * p * r / max(p + r, 1e-9):.2f}  ({tp + fn} gold complaints, {len(gold)} sentences)")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--pred")
    p.add_argument("--refs", action="store_true")
    p.add_argument("--pair", default="en-ga", choices=["en-ga", "en-tw"])
    p.add_argument("--gold")
    p.add_argument("--transcripts")
    p.add_argument("--api", default="http://127.0.0.1:8000")
    p.add_argument("--engine", default="lexicon")
    p.add_argument("--verbose", action="store_true")
    main(p.parse_args())
