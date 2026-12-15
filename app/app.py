"""Demo: speak mixed English/Twi/Ewe/Ga, see the transcript, a language tag per word and an English translation.

    MODEL=runs/lora/final LID=results/lid.json python app/app.py
Opens a Gradio page (on Colab/Kaggle it prints a public share link).
A doctor must review every transcript: this is a research demo, not a clinical tool.
"""
import os

import gradio as gr
import torch
from transformers import WhisperForConditionalGeneration, WhisperProcessor, pipeline

from csasr.lid.char_ngram import CharNgramTagger
from csasr.text import words

MODEL = os.environ.get("MODEL", "openai/whisper-small")
LID = os.environ.get("LID", "results/lid.json")
TRANSLATE = os.environ.get("TRANSLATE", "1") == "1"
COLOURS = {"en": "#cce3fd", "tw": "#caecc8", "ee": "#f9dca4", "gaa": "#e4deff"}

device = "cuda" if torch.cuda.is_available() else "cpu"
processor = WhisperProcessor.from_pretrained(MODEL)
model = WhisperForConditionalGeneration.from_pretrained(MODEL).to(device).eval()
tagger = CharNgramTagger.load(LID) if os.path.exists(LID) else None
translator = (pipeline("translation", model="facebook/nllb-200-distilled-600M", src_lang="twi_Latn",
                       tgt_lang="eng_Latn", device=0 if device == "cuda" else -1) if TRANSLATE else None)


def run(audio):
    if audio is None:
        return "", "", ""
    sr, arr = audio
    import numpy as np
    import torchaudio
    arr = arr.astype("float32")
    if arr.ndim == 2:
        arr = arr.mean(axis=1)
    if np.abs(arr).max() > 1:
        arr = arr / 32768.0
    if sr != 16_000:
        arr = torchaudio.functional.resample(torch.from_numpy(arr), sr, 16_000).numpy()
    feats = processor.feature_extractor(arr, sampling_rate=16_000, return_tensors="pt").input_features.to(device)
    with torch.no_grad():
        ids = model.generate(feats, language="english", task="transcribe", max_new_tokens=225)
    text = processor.batch_decode(ids, skip_special_tokens=True)[0].strip()
    toks = words(text)
    tags = tagger.tag(toks) if tagger else ["?"] * len(toks)
    html = " ".join(f'<span style="background:{COLOURS.get(t, "#eee")};padding:2px 4px;border-radius:4px">'
                    f'{w}<sub>{t}</sub></span>' for w, t in zip(toks, tags))
    english = translator(text)[0]["translation_text"] if translator and text else ""
    return text, html, english


demo = gr.Interface(
    fn=run,
    inputs=gr.Audio(sources=["microphone", "upload"], type="numpy", label="Speak (English mixed with Twi, Ewe or Ga)"),
    outputs=[gr.Textbox(label="Transcript"), gr.HTML(label="Language of each word"),
             gr.Textbox(label="English translation (draft)")],
    title="Ghanaian code-switched speech recognition",
    description="Research demo. A doctor must review every transcript before use.")

if __name__ == "__main__":
    demo.launch(share=True)
