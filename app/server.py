"""API for the web app (web/), which it also serves at "/".

    MODEL=runs/lora/final LID=results/lid.json uvicorn app.server:api --host 0.0.0.0 --port 8000
    (build the web app first: cd web && npm install && npm run build)
Research demo, not a clinical tool: a clinician must review every transcript.
"""
import os

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from csasr.complaints import ENGINES
from csasr.pipeline import Pipeline, decode_bytes

PAIRS = [{"id": "en-tw", "name": "English + Twi"}, {"id": "en-ga", "name": "English + Ga"}]
MODEL = os.environ.get("MODEL", "runs/lora/final" if os.path.isdir("runs/lora/final") else "openai/whisper-small")
pipe = Pipeline(MODEL, os.environ.get("LID", "results/lid.json"))
api = FastAPI(title="Code-switched clinical speech")


def _check(pair, engine):
    if pair not in {p["id"] for p in PAIRS}:
        raise HTTPException(400, f"Unknown language pair {pair!r}")
    if engine not in ENGINES:
        raise HTTPException(400, f"Unknown extraction engine {engine!r}")


@api.get("/api/settings")
def settings():
    engines = [{"id": k, "name": e["name"], "description": e["description"], "external": e["external"],
                "available": e["ready"]() is None, "reason": e["ready"]()} for k, e in ENGINES.items()]
    return {"engines": engines, "pairs": PAIRS, "model": MODEL, "device": pipe.device, "default_engine": "lexicon"}


@api.post("/api/transcribe")
def transcribe(audio: UploadFile = File(...), pair: str = Form("en-tw"), engine: str = Form("lexicon")):
    _check(pair, engine)
    try:
        samples = decode_bytes(audio.file.read())
    except Exception:
        raise HTTPException(400, "Could not read that audio. Try recording again or upload a WAV/MP3/M4A file.")
    if len(samples) < 1600:
        raise HTTPException(400, "The recording is too short.")
    return pipe.run(samples[:30 * 16_000], pair, engine)  # Whisper hears 30 s at a time


class Review(BaseModel):
    transcript: str
    pair: str = "en-tw"
    engine: str = "lexicon"


@api.post("/api/review")
def review(body: Review):
    """Re-tag, re-translate and re-extract after the clinician corrects the transcript."""
    _check(body.pair, body.engine)
    return {**pipe.analyze(body.transcript.strip(), body.pair, body.engine), "duration_s": None}


_dist = os.path.join(os.path.dirname(__file__), "..", "web", "dist")
if os.path.isdir(_dist):
    api.mount("/", StaticFiles(directory=_dist, html=True), name="web")
