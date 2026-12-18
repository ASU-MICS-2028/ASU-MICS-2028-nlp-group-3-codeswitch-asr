"""Translate mixed transcripts into English (used by scripts/translate.py and the demo app).

NLLB-200 covers Twi and Ewe but not Ga, so Ga goes through OPUS-MT (Helsinki-NLP), trained on Ga-English text.
"""
import os

import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

from csasr.lid.char_ngram import languages_for
from csasr.text import words

NLLB = "facebook/nllb-200-distilled-600M"
# The English draft is translated whole for these languages and span by span for the rest (Ga). Measured on our
# recordings (chrF, reference transcripts): Ga with OPUS-MT 21.0 whole vs 50.1 by span (it garbles the English half);
# Twi with NLLB-200 63.4 whole vs 50.1 by span (NLLB copes with mixed Twi-English and needs the context).
WHOLE_SENTENCE = {"tw", "ee"}
MODELS = {"tw": (NLLB, "twi_Latn"), "ee": (NLLB, "ewe_Latn"), "gaa": (os.environ.get("GA_MT", "Helsinki-NLP/opus-mt-gaa-en"), None)}
# GA_MT: a local copy of the Ga model. Its Hub repo only has an old-format pytorch_model.bin, which
# torch 2.6+ refuses to load; Hugging Face's converted model.safetensors is only fetched when online.


class Translator:
    def __init__(self, lang, device="cpu"):
        name, self.src = MODELS[lang]
        self.tok = AutoTokenizer.from_pretrained(name, **({"src_lang": self.src} if self.src else {}))
        self.model = AutoModelForSeq2SeqLM.from_pretrained(name).to(device).eval()
        self.device = device

    def __call__(self, texts, batch=8):
        extra = {"forced_bos_token_id": self.tok.convert_tokens_to_ids("eng_Latn")} if self.src else {}
        out = []
        for i in range(0, len(texts), batch):
            enc = self.tok(texts[i:i + batch], return_tensors="pt", padding=True, truncation=True,
                           max_length=256).to(self.device)
            with torch.no_grad():
                ids = self.model.generate(**enc, num_beams=4, max_new_tokens=256, **extra)
            out += self.tok.batch_decode(ids, skip_special_tokens=True)
        return out


def language_spans(text, tagger, pair):
    """[(lang, words)] runs of words in the same language, e.g. [("gaa", "miyɛ"), ("en", "headache")]."""
    toks = words(text)
    tags = tagger.tag(toks, languages_for(pair))
    spans, i = [], 0
    while i < len(toks):
        j = i
        while j < len(toks) and tags[j] == tags[i]:
            j += 1
        spans.append((tags[i], " ".join(toks[i:j])))
        i = j
    return spans


def translate_spans(translator, spans):
    """[(lang, words, english)]: local-language spans translated, English spans kept as spoken."""
    local = [s for t, s in spans if t != "en"]
    english = iter(translator(local)) if local else iter(())
    return [(t, s, s if t == "en" else next(english).rstrip(".")) for t, s in spans]


def translate_mixed(translator, text, tagger, pair):
    """Translate only the local-language stretches and keep the English words as spoken.
    Whole-sentence MT garbles the English half of a code-switched sentence: on our English-Ga clips
    chrF was 21.0 whole-sentence, 45.7 for no translation at all, 50.1 span by span."""
    return " ".join(e for _, _, e in translate_spans(translator, language_spans(text, tagger, pair)))
