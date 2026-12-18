"""Translate mixed transcripts into English (used by scripts/translate.py and the demo app).

NLLB-200 covers Twi and Ewe but not Ga, so Ga goes through OPUS-MT (Helsinki-NLP), trained on Ga-English text.
"""
import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

NLLB = "facebook/nllb-200-distilled-600M"
MODELS = {"tw": (NLLB, "twi_Latn"), "ee": (NLLB, "ewe_Latn"), "gaa": ("Helsinki-NLP/opus-mt-gaa-en", None)}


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
