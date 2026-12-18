"""Tests for the error analysis and the results tables. No GPU, no downloads."""
import json
import subprocess
import sys
from pathlib import Path

from csasr.eval.errors import (bootstrap_ci, confusions, is_number, letter_variants, missing_tail,
                               paired_bootstrap, problems, repeats, show_alignment, term_recall)

ROOT = Path(__file__).resolve().parents[1]


def test_confusions_and_letter_variants():
    subs, dels, ins = confusions(["me tirim yɛ me ya since yesterday"], ["me tirim ye me since yesterday today"])
    assert subs[("yɛ", "ye")] == 1
    assert dels["ya"] == 1 and ins["today"] == 1
    n_var, n_sub, _ = letter_variants(subs)
    assert (n_var, n_sub) == (1, 1)


def test_term_recall_counts_medical_words_and_numbers():
    refs = ["take two tablets of paracetamol", "your blood pressure is high"]
    hyps = ["take to tablets of paracetamol", "your blood is high"]
    med = term_recall(refs, hyps, lambda w: w in {"tablets", "paracetamol", "blood", "pressure"})
    assert (med["total"], med["correct"]) == (4, 3)
    assert med["missed"]["pressure"] == 1
    num = term_recall(refs, hyps, is_number)
    assert (num["total"], num["correct"]) == (1, 0)
    assert is_number("200") and is_number("twice") and not is_number("cedis")


def test_problem_detectors():
    assert repeats("i have i have i have fever".split())
    assert not repeats("i have fever since yesterday".split())
    ref = "one two three four five six seven eight nine ten eleven twelve".split()
    assert missing_tail(ref, ref[:6])
    assert not missing_tail(ref, ref)
    found = problems(["ɛyɛ den oo me tirim yɛ me ya", "hello there", "a b c"], ["my head hurts me", "", "a a a a b c"])
    assert found["local_letters_lost"] == [0]
    assert found["empty"] == [1]
    assert found["repetition_loop"] == [2]


def test_bootstrap_interval_contains_wer_and_paired_test():
    refs = [f"word{i} common words here" for i in range(40)]
    worse = [f"wrong{i} common words here" for i in range(40)]
    ci = bootstrap_ci(refs, worse, n=200)
    assert ci["low"] <= ci["wer"] <= ci["high"]
    assert abs(ci["wer"] - 0.25) < 1e-9
    assert paired_bootstrap(refs, worse, refs, n=200)["p_value"] == 0.0   # perfect output always better
    assert paired_bootstrap(refs, refs, worse, n=200)["p_value"] == 1.0


def test_show_alignment_marks_errors():
    out = show_alignment("me ya since yesterday", "me since yesterday today", ["tw", "tw", "en", "en"])
    lines = out.splitlines()
    assert lines[0].startswith("REF") and lines[1].startswith("HYP") and lines[3].startswith("LANG")
    assert "D" in lines[2] and "I" in lines[2]


def _write(path, rows):
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")


def test_scripts_end_to_end(tmp_path):
    refs = ["me tirim yɛ me ya since yesterday", "take two tablets of paracetamol", "i have fever"]
    _write(tmp_path / "base_kasa.jsonl", [{"id": i, "lang": "en-tw", "ref": r, "hyp": "i have"} for i, r in enumerate(refs)])
    _write(tmp_path / "lora_kasa.jsonl", [{"id": i, "lang": "en-tw", "ref": r, "hyp": r.replace("ɛ", "e")}
                                          for i, r in enumerate(refs)])
    run = lambda *args: subprocess.run([sys.executable, *args], cwd=ROOT, check=True, capture_output=True, text=True)
    run("scripts/error_analysis.py", "--pred", str(tmp_path / "lora_kasa.jsonl"), "--compare",
        str(tmp_path / "base_kasa.jsonl"), "--boot", "100", "--out", str(tmp_path / "lora_kasa_errors.md"))
    report = (tmp_path / "lora_kasa_errors.md").read_text(encoding="utf-8")
    assert "Spelling variants" in report and "Paired bootstrap" in report
    summary = json.loads((tmp_path / "lora_kasa_errors.json").read_text(encoding="utf-8"))
    assert summary["wer_loose"] == 0 and summary["wer"] > 0

    (tmp_path / "lora_kasa_scores.json").write_text(json.dumps(
        {"plain": {"wer": 0.342, "cer": 0.1, "wer_loose": 0.3, "wer_by_language": {"en": 0.2, "tw": 0.5},
                   "switch_points": {"near_switch": 0.6, "away_from_switch": 0.3, "near_words": 10, "away_words": 50}},
         "with_lm": {"alpha": 0.3, "beta": 0.5, "wer": 0.331, "cer": 0.1, "wer_loose": 0.29}}))
    out = run("scripts/make_tables.py", "--results", str(tmp_path)).stdout
    assert "| + LoRA fine-tuning | 34.2 |" in out
    assert "-1.1" in out          # LM effect
    assert "WER at language switches" in out


def test_show_alignment_crops_long_clips():
    ref = " ".join(f"w{i}" for i in range(30))
    hyp = ref.replace("w15", "x15")
    out = show_alignment(ref, hyp, center=15, span=3)
    top = out.splitlines()[0]
    assert top.startswith("REF  …") and top.endswith("…")
    assert "w12" in top and "w17" in top and "w11" not in top and "w18" not in top
