"""API for the web app (web/), which it also serves at "/".

    LID=results/lid.json uvicorn app.server:api --host 0.0.0.0 --port 8000
    (build the web app first: cd web && npm install && npm run build)

Every recording, correction and feedback tap is logged to data/usage/events.jsonl (no audio) so accuracy can be
measured from use (/api/insights); a shadow model can transcribe the same audio for a head-to-head comparison.
Audio is kept only when the request says the patient consented (keep_audio=1).
Research demo, not a clinical tool: a clinician must review every transcript.
"""
import os
import uuid

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from csasr.complaints import ENGINES
from csasr.pipeline import Pipeline, decode_bytes
from csasr.usage import UsageLog

PAIRS = [{"id": "en-tw", "name": "English + Twi"}, {"id": "en-ga", "name": "English + Ga"}]
# Offline WER % on our frozen test sets (KasaSpeech English-Twi, our English-Ga recordings): docs/worklog.md.
MODELS = {
    "auto": {"name": "Auto: best for the language pair", "path": None, "offline": {"kasa": 13.3, "ours_ga": 54.9},
             "description": "LoRA for English–Twi, LoRA + extra Ga for English–Ga (best on each in our tests)"},
    "lora": {"name": "LoRA fine-tuned", "path": "runs/lora/final", "offline": {"kasa": 13.3, "ours_ga": 58.6},
             "description": "Whisper-small + LoRA on English–Twi, Ewe and Ga"},
    "lora_gamore": {"name": "LoRA + extra Ga", "path": "runs/lora_gamore/final", "offline": {"kasa": 16.7, "ours_ga": 54.9},
                    "description": "LoRA with 10k extra Ga clips: best on English–Ga"},
    "full": {"name": "Full fine-tuning", "path": "runs/full/final", "offline": {"kasa": 15.4, "ours_ga": 58.0},
             "description": "All Whisper-small weights fine-tuned"},
    "base": {"name": "Whisper-small (zero-shot)", "path": "openai/whisper-small", "offline": {"kasa": 62.7, "ours_ga": 70.4},
             "description": "No fine-tuning: the baseline"},
}
DEFAULT_MODEL = os.environ.get("DEFAULT_MODEL", "auto")
BEST_FOR_PAIR = {"en-tw": "lora", "en-ga": "lora_gamore"}  # clinical test sets: Twi 35.4 vs 46.6, Ga 58.6 vs 54.9 WER


def _resolve(model_id, pair):
    """'auto' -> the best available model for the pair; sessions are logged under the model that actually ran."""
    if model_id != "auto":
        return model_id
    best = BEST_FOR_PAIR[pair]
    return best if _available(MODELS[best]) else "lora"
AUDIO_DIR = "data/usage/audio"

pipe = Pipeline(os.environ.get("LID", "results/lid.json"))
usage = UsageLog(os.environ.get("USAGE_LOG", "data/usage/events.jsonl"))
api = FastAPI(title="Code-switched clinical speech")


def _available(m):
    """A local model needs its files here; the Hugging Face baseline downloads (or is cached) on first use."""
    if m["path"] is None:  # auto
        return True
    return "/" in m["path"] and not m["path"].startswith("runs/") or os.path.isfile(os.path.join(m["path"], "config.json"))


def _check(pair, engine, model_id=None):
    if pair not in {p["id"] for p in PAIRS}:
        raise HTTPException(400, f"Unknown language pair {pair!r}")
    if engine not in ENGINES:
        raise HTTPException(400, f"Unknown extraction engine {engine!r}")
    if model_id is not None and (model_id not in MODELS or not _available(MODELS[model_id])):
        raise HTTPException(400, f"Speech model {model_id!r} is not available on this server")


@api.get("/api/settings")
def settings():
    engines = [{"id": k, "name": e["name"], "description": e["description"], "external": e["external"],
                "available": e["ready"]() is None, "reason": e["ready"]()} for k, e in ENGINES.items()]
    models = [{"id": k, "name": m["name"], "description": m["description"], "offline": m["offline"],
               "available": _available(m), "reason": None if _available(m) else "Model files not on this server"}
              for k, m in MODELS.items()]
    return {"engines": engines, "pairs": PAIRS, "models": models, "default_model": DEFAULT_MODEL,
            "model": MODELS[DEFAULT_MODEL]["name"], "device": pipe.device, "default_engine": "lexicon"}


@api.post("/api/transcribe")
def transcribe(audio: UploadFile = File(...), pair: str = Form("en-tw"), engine: str = Form("lexicon"),
               model: str = Form(DEFAULT_MODEL), shadow: str = Form(""), keep_audio: str = Form("0")):
    _check(pair, engine, model)
    model = _resolve(model, pair)
    if shadow:
        _check(pair, engine, shadow)
    data = audio.file.read()
    try:
        samples = decode_bytes(data)
    except Exception:
        raise HTTPException(400, "Could not read that audio. Try recording again or upload a WAV/MP3/M4A file.")
    if len(samples) < 1600:
        raise HTTPException(400, "The recording is too short.")
    samples = samples[:30 * 16_000]  # Whisper hears 30 s at a time
    result = pipe.run(samples, pair, engine, MODELS[model]["path"])
    sid = str(uuid.uuid4())
    result.update(session_id=sid, model_id=model, model=MODELS[model]["name"], shadow=None)
    shadow = _resolve(shadow, pair) if shadow else ""
    if shadow and shadow != model:  # transcribed for comparison only: scored later against the clinician's correction
        result["shadow"] = {"model_id": shadow, "transcript": pipe.transcribe(samples, MODELS[shadow]["path"])}
    kept = keep_audio == "1"
    if kept:  # only with the patient's consent (the app asks for it)
        os.makedirs(AUDIO_DIR, exist_ok=True)
        ext = os.path.splitext(audio.filename or "")[1] or ".webm"
        with open(os.path.join(AUDIO_DIR, sid + ext), "wb") as f:
            f.write(data)
    usage.add("session", id=sid, pair=pair, model_id=model, engine=engine, transcript=result["transcript"],
              shadow=result["shadow"], complaints=[c["label"] for c in result["complaints"]],
              latency_s=result["timings"]["total_s"], duration_s=result["duration_s"], audio_kept=kept)
    return result


class Review(BaseModel):
    transcript: str
    pair: str = "en-tw"
    engine: str = "lexicon"
    session_id: str | None = None
    model_id: str | None = None


@api.post("/api/review")
def review(body: Review):
    """Re-tag, re-translate and re-extract after the clinician corrects the transcript; the correction is logged."""
    _check(body.pair, body.engine)
    text = body.transcript.strip()
    if body.session_id:
        usage.add("correction", id=body.session_id, transcript=text)
    return {**pipe.analyze(text, body.pair, body.engine), "duration_s": None, "session_id": body.session_id,
            "model_id": body.model_id, "model": MODELS.get(body.model_id or "", {}).get("name", body.model_id)}


class Feedback(BaseModel):
    session_id: str
    kind: str  # complaint | missed | rating
    label: str | None = None
    verdict: str | None = None  # correct | wrong
    value: int | None = None  # 1-5


@api.post("/api/feedback")
def feedback(body: Feedback):
    ok = (body.kind == "complaint" and body.label and body.verdict in {"correct", "wrong"}) or \
         (body.kind == "missed" and body.label) or (body.kind == "rating" and body.value in range(1, 6))
    if not ok:
        raise HTTPException(400, "Feedback must be a complaint verdict, a missed complaint or a 1-5 rating")
    usage.add("feedback", id=body.session_id, **body.model_dump(exclude={"session_id"}, exclude_none=True))
    return {"ok": True}


@api.get("/api/insights")
def insights():
    return usage.insights(pipe.tagger)


_dist = os.path.join(os.path.dirname(__file__), "..", "web", "dist")
if os.path.isdir(_dist):
    api.mount("/", StaticFiles(directory=_dist, html=True), name="web")
