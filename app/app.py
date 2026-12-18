"""Demo: a patient speaks English mixed with Twi or Ga; the clinician gets the words exactly as spoken,
the language of each word, and an English draft to review.

    MODEL=runs/lora/final LID=results/lid.json python app/app.py
Prints a public Gradio link (share=True), so it also works from Colab.
A clinician must review every transcript: this is a research demo, not a clinical tool.
"""
import html
import os

import gradio as gr
import numpy as np
import torch
import torchaudio
from transformers import WhisperForConditionalGeneration, WhisperProcessor

from csasr.lid.char_ngram import CharNgramTagger, languages_for
from csasr.mt import Translator, translate_mixed
from csasr.text import words

MODEL = os.environ.get("MODEL", "runs/lora/final" if os.path.isdir("runs/lora/final") else "openai/whisper-small")
LID = os.environ.get("LID", "results/lid.json")
PAIRS = {"English + Twi": "en-tw", "English + Ga": "en-ga"}
NAMES = {"en": "English", "tw": "Twi", "gaa": "Ga", "ee": "Ewe"}

device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
processor = WhisperProcessor.from_pretrained(MODEL)
model = WhisperForConditionalGeneration.from_pretrained(MODEL).to(device).eval()
tagger = CharNgramTagger.load(LID) if os.path.exists(LID) else None
_translators = {}


def translate(text, pair):
    lang = languages_for(pair)[-1]  # the local language: "tw" or "gaa"
    try:
        if lang not in _translators:  # loaded on first use: each model is a few hundred MB
            _translators[lang] = Translator(lang, device)
        if tagger:  # keep English words, translate only the Twi/Ga stretches
            return translate_mixed(_translators[lang], text, tagger, pair)
        return _translators[lang]([text])[0]
    except Exception as e:  # a missing translation model must not cost the clinician the transcript
        return f"(English draft unavailable: {type(e).__name__})"


def to_16k(audio):
    sr, arr = audio
    if np.issubdtype(arr.dtype, np.integer):  # by type, not loudness: decoded float audio can peak above 1
        arr = arr / np.iinfo(arr.dtype).max
    arr = arr.astype("float32")
    if arr.ndim == 2:
        arr = arr.mean(axis=1)
    if sr != 16_000:
        arr = torchaudio.functional.resample(torch.from_numpy(arr), sr, 16_000).numpy()
    return arr


def tagged_html(text, pair):
    toks = words(text)
    if not toks:
        return ""
    tags = tagger.tag(toks, languages_for(pair)) if tagger else ["?"] * len(toks)
    out, switches = [], 0
    for i, (w, t) in enumerate(zip(toks, tags)):
        if i and t != tags[i - 1]:
            out.append('<span class="switch" title="language switch"></span>')
            switches += 1
        out.append(f'<span class="w {t}">{html.escape(w)}<small>{t}</small></span>')
    counts = {t: tags.count(t) for t in dict.fromkeys(tags)}
    share = " · ".join(f'<span class="dot {t}"></span>{NAMES.get(t, t)} {100 * n // len(tags)}%' for t, n in counts.items())
    return (f'<div class="tags">{"".join(out)}</div>'
            f'<div class="meta">{share} · {switches} switch{"es" if switches != 1 else ""}</div>')


def transcribe(audio, pair_label):
    if audio is None:
        return "", "", ""
    feats = processor.feature_extractor(to_16k(audio), sampling_rate=16_000, return_tensors="pt").input_features
    with torch.no_grad():
        ids = model.generate(feats.to(device), language="english", task="transcribe", num_beams=5,
                             no_repeat_ngram_size=4, max_new_tokens=225)
    text = processor.batch_decode(ids, skip_special_tokens=True)[0].strip()
    return text, *review(text, pair_label)


def review(text, pair_label):
    """Re-tag and re-translate after the clinician corrects the transcript."""
    pair = PAIRS[pair_label]
    return tagged_html(text, pair), translate(text, pair) if text.strip() else ""


CSS = """
.gradio-container {max-width: 1100px !important; margin: auto}
#head h1 {font-size: 1.6rem; margin: 0} #head p {margin: .25rem 0 0; opacity: .75}
.warn {border-left: 4px solid #f59e0b; background: rgba(245,158,11,.12); padding: .6rem .9rem; border-radius: 6px}
.tags {line-height: 2.6; font-size: 1.05rem}
.w {padding: .2rem .45rem; border-radius: 6px; margin: 0 .12rem; white-space: nowrap; color: #111}
.w small {font-size: .62rem; margin-left: .25rem; opacity: .65; text-transform: uppercase}
.switch {display: inline-block; width: 2px; height: 1.6rem; background: #ef4444; margin: 0 .3rem; vertical-align: middle}
.meta {margin-top: .5rem; font-size: .85rem; opacity: .8}
.dot {display: inline-block; width: .7rem; height: .7rem; border-radius: 50%; margin-right: .25rem; vertical-align: middle}
.en {background: #cce3fd} .tw {background: #caecc8} .gaa {background: #e4deff} .ee {background: #f9dca4}
"""

with gr.Blocks(title="Code-switched clinical speech") as demo:
    gr.HTML('<div id="head"><h1>Code-switched clinical speech recognition</h1>'
            '<p>English mixed with Twi or Ga, written down exactly as spoken. ICS554 · Group 3 · Ashesi University</p></div>')
    with gr.Row():
        with gr.Column(scale=4):
            pair = gr.Radio(list(PAIRS), value="English + Twi", label="Languages the patient mixes")
            audio = gr.Audio(sources=["microphone", "upload"], type="numpy", label="Patient speech")
            go = gr.Button("Transcribe", variant="primary")
            gr.Markdown(f"Model: `{MODEL}` on {device}")
        with gr.Column(scale=6):
            text = gr.Textbox(label="Transcript, exactly as spoken (edit to correct, then Update)", lines=3)
            update = gr.Button("Update tags and English draft", size="sm")
            tags = gr.HTML(label="Language of each word")
            english = gr.Textbox(label="English draft (machine translation)", lines=3)
            gr.HTML('<div class="warn"><b>Research demo, not a clinical tool.</b> '
                    'A clinician must review every transcript and translation before use.</div>')
    go.click(transcribe, [audio, pair], [text, tags, english])
    update.click(review, [text, pair], [tags, english])

if __name__ == "__main__":
    demo.launch(share=os.environ.get("SHARE", "1") == "1", css=CSS, theme=gr.themes.Soft())
