"""Collect results/*_scores.json into Markdown tables for the README/report.

    python scripts/summarize.py [--results results] [--out results/summary.md]

Files are named <system>_<testset>_scores.json (e.g. lora_ours_ga_scores.json). Missing -> '–'.
"""
import argparse
import json
import os

SYSTEMS = ["base", "lora", "full", "lora_gamore", "lora_all"]
TESTS = ["kasa", "ewe", "ga", "ours_ga"]
NA = "–"


def pct(x):
    return NA if x is None else f"{100 * x:.1f}"


def load(folder):
    out = {}
    for s in SYSTEMS:
        for t in TESTS:
            path = os.path.join(folder, f"{s}_{t}_scores.json")
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    out[s, t] = json.load(f)
    return out


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return "\n".join(lines + ["| " + " | ".join(r) + " |" for r in rows])


def wer_cell(sc):
    if not sc:
        return NA
    ci = sc.get("wer_ci95")
    return pct(sc["wer"]) + (f" [{pct(ci[0])}, {pct(ci[1])}]" if ci else "")


def main(a):
    r = load(a.results)
    get = lambda s, t, part: r.get((s, t), {}).get(part)
    out = []

    rows = []
    for s in SYSTEMS:
        rows.append([s] + [wer_cell(get(s, t, "plain")) for t in TESTS])
        rows.append([f"{s} + n-gram LM"] + [pct(get(s, t, "with_lm")["wer"]) if get(s, t, "with_lm") else NA
                                          for t in TESTS])
    out += ["### WER % (95% bootstrap CI)", "", table(["system"] + TESTS, rows), ""]

    for t in ("kasa", "ours_ga"):
        langs = sorted({l for s in SYSTEMS for l in (get(s, t, "plain") or {}).get("wer_by_language", {})})
        rows = []
        for s in SYSTEMS:
            p = get(s, t, "plain") or {}
            bl, sw = p.get("wer_by_language", {}), p.get("switch_points", {})
            rows.append([s] + [pct(bl.get(l)) for l in langs]
                        + [pct(sw.get("near_switch")), pct(sw.get("away_from_switch"))])
        out += [f"### {t}: WER % by language and at switch points", "",
                table(["system"] + langs + ["near switch", "away from switch"], rows), ""]

    rows = [[s] + [pct((get(s, t, "plain") or {}).get("wer_loose")) for t in TESTS] for s in SYSTEMS]
    out += ["### Loose WER % (ɛ/ɔ folded to e/o)", "", table(["system"] + TESTS, rows), ""]

    rows = [[s] + [pct((get(s, t, "plain") or {}).get("wer_no_fillers")) for t in TESTS] for s in SYSTEMS]
    out += ["### WER % without hesitations (err, erhh, um, ... removed from both sides)", "",
            table(["system"] + TESTS, rows), ""]

    md = "\n".join(out)
    print(md)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(md + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--results", default="results")
    p.add_argument("--out")
    main(p.parse_args())
