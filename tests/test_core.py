"""Run `pytest` before pushing. These tests need no GPU and no downloads."""
import numpy as np

from csasr.data.mix import join
from csasr.eval.metrics import align, paired_bootstrap, switch_point_wer, wer, wer_by_language, wer_ci
from csasr.lid.char_ngram import CharNgramTagger, languages_for
from csasr.lm.ngram import TrigramLM, rescore
from csasr.text import fold_letters, normalize


def test_normalize_keeps_ghanaian_letters():
    assert normalize("Me tirim YƐ me ya, since yesterday!") == "me tirim yɛ me ya since yesterday"
    assert normalize("Ɔ̀kɔ") == "ɔkɔ"  # tone mark removed, ɔ kept
    assert fold_letters("yɛ ɔkɔ ɖe") == "ye oko de"


def test_wer_and_alignment():
    assert wer(["I have fever"], ["I have fever"]) == 0.0
    assert abs(wer(["I have fever"], ["I have fevr"]) - 1 / 3) < 1e-9
    ops = [op for op, _, _ in align("a b c".split(), "a x c d".split())]
    assert ops.count("sub") == 1 and ops.count("ins") == 1


def test_loose_wer_forgives_letter_variants():
    assert wer(["me yɛ"], ["me ye"]) > 0
    assert wer(["me yɛ"], ["me ye"], loose=True) == 0


def test_per_language_and_switch_points():
    ref, hyp = ["me tirim yɛ me ya since yesterday"], ["me tirim ye me ya since yesterday"]
    tags = [["tw", "tw", "tw", "tw", "tw", "en", "en"]]
    by_lang = wer_by_language(ref, hyp, tags)
    assert by_lang["en"] == 0 and by_lang["tw"] > 0
    sw = switch_point_wer(ref, hyp, tags, window=1)
    assert sw["near_words"] == 2  # "ya" and "since" sit next to the switch


def test_bootstrap_ci_and_paired():
    refs = ["I have fever", "me tirim yɛ me ya", "since yesterday", "take this twice a day"] * 5
    noisy = ["I halve fevr", "me tirim ye me ya", "since yesterday", "take this twice day"] * 5
    lo, hi = wer_ci(refs, noisy, n=200)
    assert lo <= wer(refs, noisy) <= hi
    assert wer_ci(refs, refs, n=50) == (0.0, 0.0)
    assert paired_bootstrap(refs, noisy, refs, n=200) > 0.95


def test_char_ngram_tagger():
    data = {
        "en": ["I have had fever since yesterday", "the doctor gave me medicine", "my head is paining me",
               "please take this twice a day", "how are you feeling today"],
        "tw": ["me tirim yɛ me ya", "ɛhe na ɛyɛ wo ya", "me nsa yɛ me ya paa", "wo ho te sɛn nnɛ",
               "nsuo no asa me nom nsuo"],
    }
    tagger = CharNgramTagger.train(data)
    tags = tagger.tag("me tirim yɛ me ya since yesterday".split())
    assert tags[:3] == ["tw", "tw", "tw"]
    assert tags[-1] == "en"
    assert set(tagger.tag(["me", "since"], ["tw"])) == {"tw"}
    assert languages_for("en-ga") == ["en", "gaa"]


def test_ngram_lm_prefers_real_words():
    lm = TrigramLM.train(["I have fever", "I have fever since yesterday", "I have a headache"])
    assert lm.logprob("I have fever") > lm.logprob("I halve fevr")
    nbest = [("I halve fever", -1.0), ("I have fever", -1.1)]
    assert rescore(nbest, lm, alpha=1.0) == "I have fever"


def test_join_clips():
    a = {"array": np.ones(16000, dtype=np.float32), "text": "I have fever"}
    b = {"array": np.ones(8000, dtype=np.float32), "text": "me tirim yɛ me ya"}
    out = join(a, b, pause_s=0.5)
    assert len(out["array"]) == 16000 + 8000 + 8000
    assert out["text"] == "I have fever me tirim yɛ me ya"


def test_folder_csv_reads_financial_inclusion_layout(tmp_path):
    """Tab-separated data.csv whose paths start with two folders that do not exist locally."""
    import pytest
    pytest.importorskip("datasets")
    from csasr.data.sources import folder_csv
    (tmp_path / "audios").mkdir()
    (tmp_path / "audios" / "GaFm21-x.ogg").write_bytes(b"")
    (tmp_path / "data.csv").write_text("Audio Filepath\tTranscription\tTranslation\n"
                                       "a/b/audios/GaFm21-x.ogg\tmiyɛ\tI am\n"
                                       "a/b/audios/missing.ogg\tfoo\tbar\n", encoding="utf-8")
    ds = folder_csv(str(tmp_path), "gaa", "fisd-ga")
    assert ds["text"] == ["miyɛ"]


def test_translate_mixed_keeps_english_spans():
    import pytest
    pytest.importorskip("transformers")
    from csasr.mt import translate_mixed

    class Tagger:
        def tag(self, toks, langs):
            return ["gaa" if t in ("miyɛ", "kɛjɛ") else "en" for t in toks]

    out = translate_mixed(lambda spans: [f"<{s}>." for s in spans], "Miyɛ headache kɛjɛ yesterday", Tagger(), "en-ga")
    assert out == "<miyɛ> headache <kɛjɛ> yesterday"


def test_drop_fillers_keeps_local_words():
    from csasr.eval.metrics import drop_fillers
    assert drop_fillers("Nkɔ paracetamol shi pain err eyaaa") == "nkɔ paracetamol shi pain eyaaa"
    assert drop_fillers("eh me ya") == "eh me ya"
