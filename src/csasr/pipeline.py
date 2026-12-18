"""Speech in, everything the app shows out: verbatim transcript, language spans, English draft, key complaints.

Used by the web app's API (app/server.py) and the Gradio demo (app/app.py).
"""
import time
from collections import OrderedDict

import numpy as np
import torch
from transformers import WhisperForConditionalGeneration, WhisperProcessor

from csasr.complaints import ENGINES
from csasr.lid.char_ngram import CharNgramTagger, languages_for
from csasr.mt import WHOLE_SENTENCE, Translator, language_spans, translate_spans
from csasr.text import words

SR = 16_000


def to_16k(sr, arr):
    """Mono float32 at 16 kHz. Integer audio is scaled by its type, never by loudness:
    decoded float audio can peak just above 1 and must not be divided down to silence."""
    import torchaudio
    if np.issubdtype(arr.dtype, np.integer):
        arr = arr / np.iinfo(arr.dtype).max
    arr = np.asarray(arr, dtype="float32")
    if arr.ndim == 2:
        arr = arr.mean(axis=1)
    if sr != SR:
        arr = torchaudio.functional.resample(torch.from_numpy(arr), sr, SR).numpy()
    return arr


def decode_bytes(data):
    """Any browser recording (webm/opus, mp4/aac, wav, ogg) -> mono float32 at 16 kHz."""
    from torchcodec.decoders import AudioDecoder
    samples = AudioDecoder(data, sample_rate=SR, num_channels=1).get_all_samples()
    return samples.data[0].numpy().astype("float32")


class Pipeline:
    """Speech models are loaded on first use and at most two stay in memory (the active one and a shadow)."""

    def __init__(self, lid, device=None, keep=2):
        self.device = device or ("cuda" if torch.cuda.is_available() else
                                 "mps" if torch.backends.mps.is_available() else "cpu")
        self.tagger = CharNgramTagger.load(lid)
        self._asr, self._keep = OrderedDict(), keep
        self._translators = {}

    def asr(self, path):
        if path not in self._asr:
            if len(self._asr) >= self._keep:
                self._asr.popitem(last=False)
            self._asr[path] = (WhisperProcessor.from_pretrained(path),
                               WhisperForConditionalGeneration.from_pretrained(path, dtype=torch.float32)  # fp16 on disk is fine
                               .to(self.device).eval())
        self._asr.move_to_end(path)
        return self._asr[path]

    def transcribe(self, audio16k, path):
        processor, model = self.asr(path)
        feats = processor.feature_extractor(audio16k, sampling_rate=SR, return_tensors="pt").input_features
        with torch.no_grad():
            ids = model.generate(feats.to(self.device), language="english", task="transcribe", num_beams=5,
                                 no_repeat_ngram_size=4, max_new_tokens=225)
        return processor.batch_decode(ids, skip_special_tokens=True)[0].strip()

    def translator(self, lang):
        if lang not in self._translators:  # loaded on first use: each model is a few hundred MB
            self._translators[lang] = Translator(lang, self.device)
        return self._translators[lang]

    def analyze(self, text, pair, engine="lexicon"):
        """Everything after speech recognition. Runs again when a clinician corrects the transcript."""
        toks = words(text)
        tags = self.tagger.tag(toks, languages_for(pair)) if toks else []
        spans = language_spans(text, self.tagger, pair) if toks else []
        result = {"transcript": text, "pair": pair, "engine": engine,
                  "words": [{"text": w, "lang": t} for w, t in zip(toks, tags)],
                  "spans": [{"lang": l, "text": s} for l, s in spans],
                  "switches": sum(a != b for a, b in zip(tags, tags[1:])),
                  "shares": {t: round(tags.count(t) / len(tags), 3) for t in dict.fromkeys(tags)},
                  "english": "", "complaints": [], "complaints_error": None}
        if not spans:
            return result
        try:  # a missing translation model must not cost the clinician the transcript
            lang = languages_for(pair)[-1]
            translated = translate_spans(self.translator(lang), spans)  # per span: complaints keep their own words
            result["english"] = (self.translator(lang)([text])[0] if lang in WHOLE_SENTENCE
                                 else " ".join(e for _, _, e in translated))
        except Exception as e:
            result["complaints_error"] = f"English draft unavailable ({type(e).__name__})"
            translated = [(l, s, s) for l, s in spans]
        chosen = ENGINES.get(engine)
        problem = "Unknown extraction engine" if chosen is None else chosen["ready"]()
        if problem:
            result["complaints_error"] = problem
            return result
        try:
            result["complaints"] = chosen["run"](translated)
        except Exception as e:
            result["complaints_error"] = f"{chosen['name']} failed ({type(e).__name__})"
        return result

    def run(self, audio16k, pair, engine, path):
        t0 = time.time()
        text = self.transcribe(audio16k, path)
        t1 = time.time()
        result = self.analyze(text, pair, engine)
        result["duration_s"] = round(len(audio16k) / SR, 1)
        result["timings"] = {"asr_s": round(t1 - t0, 2), "total_s": round(time.time() - t0, 2)}
        return result
