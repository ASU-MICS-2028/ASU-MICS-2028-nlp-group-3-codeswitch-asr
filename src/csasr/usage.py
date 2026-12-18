"""Usage-based evaluation: every recording, clinician correction and feedback tap is an event in a JSON-lines log;
insights() turns the log into live accuracy per model and language pair, and head-to-head comparisons from
shadow transcriptions scored against the same corrections.

A clinician's corrected transcript is the reference for that recording. Corrections only cover errors the
clinician noticed, so live WER is a lower bound. Audio is never logged; it is kept (elsewhere) only with consent.
"""
import json
import os
import threading
import time
from collections import defaultdict

from csasr.eval.metrics import cer, paired_bootstrap, switch_point_wer, wer, wer_by_language
from csasr.lid.char_ngram import languages_for
from csasr.text import normalize, words

_lock = threading.Lock()


class UsageLog:
    def __init__(self, path="data/usage/events.jsonl"):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)

    def add(self, event_type, **fields):
        event = {"type": event_type, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **fields}
        with _lock, open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")

    def events(self):
        if not os.path.exists(self.path):
            return []
        with open(self.path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]

    def insights(self, tagger):
        events = self.events()
        sessions = {e["id"]: e for e in events if e["type"] == "session"}
        corrections, verdicts, missed, ratings = {}, defaultdict(dict), defaultdict(set), {}
        for e in events:
            sid = e.get("id")
            if sid not in sessions:
                continue
            if e["type"] == "correction":
                corrections[sid] = e["transcript"]  # the latest edit wins
            elif e["type"] == "feedback" and e["kind"] == "complaint":
                verdicts[sid][e["label"]] = e["verdict"]
            elif e["type"] == "feedback" and e["kind"] == "missed":
                missed[sid].add(e["label"])
            elif e["type"] == "feedback" and e["kind"] == "rating":
                ratings[sid] = e["value"]

        def score(ids, hyp_of):
            refs = [corrections[i] for i in ids]
            hyps = [hyp_of(i) for i in ids]
            tags = [tagger.tag(words(r), languages_for(sessions[i]["pair"])) for r, i in zip(refs, ids)]
            sw = switch_point_wer(refs, hyps, tags)
            return {"wer": wer(refs, hyps), "cer": cer(refs, hyps),
                    "wer_by_language": wer_by_language(refs, hyps, tags),
                    "switch": {"near": sw.get("near_switch"), "away": sw.get("away_from_switch")}}

        groups = defaultdict(list)
        for sid, s in sessions.items():
            groups[(s["model_id"], s["pair"])].append(sid)
        models = []
        for (model_id, pair), ids in sorted(groups.items()):
            done = [i for i in ids if i in corrections]
            edited = [i for i in done if normalize(corrections[i]) != normalize(sessions[i]["transcript"])]
            right = sum(v == "correct" for i in ids for v in verdicts[i].values())
            wrong = sum(v == "wrong" for i in ids for v in verdicts[i].values())
            miss = sum(len(missed[i]) for i in ids)
            rated = [ratings[i] for i in ids if i in ratings]
            row = {"model_id": model_id, "pair": pair, "sessions": len(ids), "corrected": len(done),
                   "edit_rate": len(edited) / len(ids),
                   "complaints": {"correct": right, "wrong": wrong, "missed": miss,
                                  "precision": right / (right + wrong) if right + wrong else None,
                                  "recall": right / (right + miss) if right + miss else None},
                   "rating": sum(rated) / len(rated) if rated else None, "ratings": len(rated),
                   "latency_s": sum(sessions[i].get("latency_s") or 0 for i in ids) / len(ids),
                   "wer": None, "cer": None, "wer_by_language": {}, "switch": {"near": None, "away": None}}
            if done:
                row.update(score(done, lambda i: sessions[i]["transcript"]))
            models.append(row)

        pairs = defaultdict(list)  # recordings that a shadow model also transcribed, and a clinician corrected
        for sid, s in sessions.items():
            if s.get("shadow") and sid in corrections:
                pairs[(s["pair"], s["model_id"], s["shadow"]["model_id"])].append(sid)
        comparisons = []
        for (pair, a, b), ids in sorted(pairs.items()):
            refs = [corrections[i] for i in ids]
            hyp_a = [sessions[i]["transcript"] for i in ids]
            hyp_b = [sessions[i]["shadow"]["transcript"] for i in ids]
            comparisons.append({"pair": pair, "a": a, "b": b, "sessions": len(ids), "wer_a": wer(refs, hyp_a),
                                "wer_b": wer(refs, hyp_b), "p_b_better": paired_bootstrap(refs, hyp_a, hyp_b)})
        return {"total_sessions": len(sessions), "corrected_sessions": len(corrections),
                "since": min((s["time"] for s in sessions.values()), default=None),
                "models": models, "comparisons": comparisons}


if __name__ == "__main__":
    import tempfile

    class Tagger:
        def tag(self, toks, langs):
            return ["gaa" if t.endswith("ɛ") else "en" for t in toks]

    log = UsageLog(os.path.join(tempfile.mkdtemp(), "events.jsonl"))
    log.add("session", id="s1", pair="en-ga", model_id="lora", transcript="miyɛ headache yesterday", latency_s=4.0,
            shadow={"model_id": "base", "transcript": "me a headache yesterday"})
    log.add("correction", id="s1", transcript="Miyɛ headache since yesterday")
    log.add("feedback", id="s1", kind="complaint", label="Headache", verdict="correct")
    log.add("feedback", id="s1", kind="missed", label="Dizziness")
    log.add("feedback", id="s1", kind="rating", value=4)
    out = log.insights(Tagger())
    m = out["models"][0]
    assert out["total_sessions"] == 1 and m["corrected"] == 1 and m["edit_rate"] == 1.0, out
    assert abs(m["wer"] - 0.25) < 1e-9 and m["complaints"]["precision"] == 1.0 and m["complaints"]["recall"] == 0.5, m
    c = out["comparisons"][0]
    assert c["a"] == "lora" and c["b"] == "base" and c["wer_b"] > c["wer_a"], c
    print("ok")
