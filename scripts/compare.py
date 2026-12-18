"""Paired bootstrap comparison of two systems on the same test set.

    python scripts/compare.py results/base_ours_ga.jsonl results/lora_ours_ga.jsonl

Prints each WER, the difference (b - a), and the fraction of resamples where b beats a.
"""
import argparse
import json

from csasr.eval.metrics import paired_bootstrap, wer, wer_ci


def read(path):
    with open(path, encoding="utf-8") as f:
        return {r["id"]: r for r in map(json.loads, f)}


def main(a):
    rows_a, rows_b = read(a.a), read(a.b)
    ids = [i for i in rows_a if i in rows_b]  # pair clips by id
    refs = [rows_a[i]["ref"] for i in ids]
    hyps_a = [rows_a[i]["hyp"] for i in ids]
    hyps_b = [rows_b[i]["hyp"] for i in ids]
    wa, wb = wer(refs, hyps_a), wer(refs, hyps_b)
    print(f"clips paired: {len(ids)}")
    for name, w, h in ((a.a, wa, hyps_a), (a.b, wb, hyps_b)):
        lo, hi = wer_ci(refs, h, n=a.n)
        print(f"{name}: WER {100 * w:.1f}% (95% CI {100 * lo:.1f}-{100 * hi:.1f})")
    print(f"difference (b - a): {100 * (wb - wa):+.1f} points")
    print(f"P(b better than a) over {a.n} resamples: {paired_bootstrap(refs, hyps_a, hyps_b, n=a.n):.3f}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--n", type=int, default=1000)
    main(p.parse_args())
