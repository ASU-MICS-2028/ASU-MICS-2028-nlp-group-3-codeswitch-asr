"""Key complaint extraction: what the patient is complaining about, for a clinician to check. Not a diagnosis.

Input = the translated spans [(lang, words as spoken, english)] from csasr.mt.translate_spans, so every
item can point back to the patient's own words, even when they said it in Twi or Ga.
Engines are plain functions in ENGINES; the app's settings page lists them and picks one per request.
"""
import json
import os
import re

CATEGORIES = ("red_flag", "symptom", "duration", "medication", "body_part")

# (pattern on English text, label). Order matters: the first label that matches a phrase wins.
SYMPTOMS = [
    (r"chest (pain|tight\w*|hurt\w*)|tight\w* (in )?(my )?chest|chest feels tight", "Chest pain / tightness"),
    (r"(short(ness)? of|difficult\w* |can ?not )breath\w*|breathless", "Difficulty breathing"),
    (r"head ?aches?|heahache|head (is )?(paining|hurting)|my head", "Headache"),
    (r"fever\w*|feverish|hot body|temperature", "Fever"),
    (r"cough\w*", "Cough"),
    (r"dizz\w*|giddy", "Dizziness"),
    (r"vomit\w*|throw\w* up", "Vomiting"),
    (r"nause\w*", "Nausea"),
    (r"diarrh\w*|running stomach", "Diarrhoea"),
    (r"stomach (\w+ )?(pain\w*|ache\w*|hurt\w*)|(pain\w*|ache\w*) (in )?(my )?stomach|stomach ?ache", "Stomach pain"),
    (r"(throat (hurt\w*|pain\w*|sore)|sore throat)", "Sore throat"),
    (r"(body|joints?) (is )?(ach\w*|pain\w*)|aching", "Body aches"),
    (r"can ?not sleep|cannot sleep|unable to sleep|no sleep|insomnia", "Trouble sleeping"),
    (r"not eating|no appetite|(loss of|poor) appetite|can ?not eat", "Poor appetite"),
    (r"weak\w*|tired\w*|fatigue", "Weakness / tiredness"),
    (r"rash\w*|itch\w*", "Rash / itching"),
    (r"swell\w*|swollen", "Swelling"),
    (r"bleed\w*|blood in", "Bleeding"),
    (r"malaria", "Malaria (reported)"),
    (r"blood pressure", "Blood pressure"),
    (r"convuls\w*|seizure\w*|fit\b", "Convulsions"),
    (r"unconscious|faint\w*|collaps\w*", "Fainting"),
    (r"pain\w*|hurt\w*|ache\w*", "Pain"),
]
# Clinical words in the patient's own language, checked on the words as spoken, because the translation of
# local body-part words is the weakest link ("me tirim yɛ me ya", my head hurts, came out as "my mind hurts").
# Only words we are sure of: common Twi, and two Ga words also glossed in our English-Ga test recordings
# (so recall on complaints said in Ga is optimistic). Words may carry a possessive prefix (Ga n-musu, "my stomach").
# (pattern on the local span, label, needs a pain word in the same span)
LOCAL = {
    "tw": [(r"tiri\w*|\bti\b|\btrim\b", "Headache", True),  # Whisper often writes "tirim" (head) as "trim" (r"yafunu\w*", "Stomach pain", True),
           (r"nkoko\w*", "Chest pain / tightness", True), (r"atiridii|ɛhuru", "Fever", False), (r"ɛwa", "Cough", False)],
    "gaa": [(r"\w*musu\w*", "Stomach pain", True), (r"\w*tsofa\w*", "Medicine (tsofa)", False)],
}
PAIN_WORDS = {"tw": r"\bya\b|yea", "gaa": r"\bwa\b|ewa|ŋɔ"}
RED_FLAGS = {"Chest pain / tightness", "Difficulty breathing", "Bleeding", "Convulsions", "Fainting"}
MEDICATIONS = r"paracetamol|panadol|ibuprofen|aspirin|amoxicillin|antibiotics?|coartem|artemether|lumefantrine|" \
              r"metformin|insulin|injection|tablets?|syrup|medicine|drugs?"
BODY_PARTS = r"head|stomach|belly|chest|throat|back|legs?|arms?|eyes?|ears?|knees?|joints?|body"
NUM = r"\d+|one|two|three|four|five|six|seven|eight|nine|ten|a few|several"
DURATIONS = [
    rf"(since|for|from) (yesterday|last (night|week|month)|this morning|({NUM}) (days?|weeks?|months?|hours?))",
    rf"({NUM}) (days?|weeks?|months?|hours?)( now| ago)?",
    r"since yesterday|yesterday|this morning|last night|at night|every day|daily|suddenly",
    rf"({NUM}) times( (a|per) day| this morning| today)?|twice( a day)?",
]


def _find(pattern, text):
    return [m.group(0) for m in re.finditer(rf"\b(?:{pattern})\b", text, flags=re.I)]


def lexicon(spans):
    """Rule-based: clinical word lists and duration/dose patterns over each span's English."""
    items, seen = [], set()

    def add(label, category, evidence, detail, lang):
        if (label, category) not in seen:
            seen.add((label, category))
            items.append({"label": label, "category": category, "evidence": evidence, "detail": detail, "lang": lang})

    # Local clinical words first, over each stretch and its neighbours: the tagger can put a mis-heard body word
    # in an English stretch ("me trim | yɛ me ya", my head hurts me), so one stretch alone can miss the pair.
    local = next((l for l, _, _ in spans if l in LOCAL), None)
    for i, (lang, said, _) in enumerate(spans):
        if lang != local:
            continue
        window = " ".join(s for _, s, _ in spans[max(0, i - 1):i + 2])
        for pattern, label, needs_pain in LOCAL[local]:
            if _find(pattern, window) and (not needs_pain or _find(PAIN_WORDS[local], window)):
                cat = "medication" if label.startswith("Medicine") else "red_flag" if label in RED_FLAGS else "symptom"
                said_parts = [s for _, s, _ in spans[max(0, i - 1):i + 2]
                              if _find(pattern, s) or (needs_pain and _find(PAIN_WORDS[local], s))]
                add(label, cat, " ".join(said_parts), "said in " + {"tw": "Twi", "gaa": "Ga"}[local], local)

    for lang, said, english in spans:
        evidence = lambda hit: hit if lang == "en" else said  # Twi/Ga: point at the words the patient used
        covered = english.lower()
        for pattern, label in SYMPTOMS:
            for hit in _find(pattern, covered):
                if label == "Pain" and any(l != "Pain" for l, c in seen if c in ("symptom", "red_flag")):
                    continue  # a specific pain is already listed
                cat = "red_flag" if label in RED_FLAGS else "symptom"
                add(label, cat, evidence(hit), "flag for review" if cat == "red_flag" else "reported", lang)
                covered = covered.replace(hit.lower(), " ")
        for pattern in DURATIONS:
            for hit in _find(pattern, english):
                add(hit[0].upper() + hit[1:], "duration", evidence(hit), "onset / frequency", lang)
        for hit in _find(MEDICATIONS, english):
            add(hit.capitalize(), "medication", evidence(hit), "mentioned", lang)
        for hit in _find(BODY_PARTS, english):
            add(hit.capitalize(), "body_part", evidence(hit), "location", lang)
    # a child with fever is a red flag in an outpatient clinic
    if any(i["label"] == "Fever" for i in items) and any(_find(r"child|baby|son|daughter", e) for _, _, e in spans):
        items.insert(0, {"label": "Fever in a child", "category": "red_flag", "evidence": "child", "detail": "flag for review", "lang": "en"})
    return sorted(items, key=lambda i: CATEGORIES.index(i["category"]))


CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5-5")
_ITEM = {"type": "object", "additionalProperties": False, "required": ["label", "category", "evidence", "detail", "lang"],
         "properties": {"label": {"type": "string"}, "category": {"type": "string", "enum": list(CATEGORIES)},
                        "evidence": {"type": "string"}, "detail": {"type": "string"}, "lang": {"type": "string"}}}
_PROMPT = """A patient in a Ghanaian clinic spoke English mixed with Twi or Ga. Below is the verbatim transcript split
into language spans, each with a machine English translation. List the patient's key complaints for a clinician
to review: symptoms, durations or onset, medications or doses, body parts, and red flags that need prompt
attention (chest pain, difficulty breathing, bleeding, convulsions, fainting, a child with fever).
Rules: only what the patient said; never diagnose or guess a cause. "evidence" = the exact words from the
"said" field the item comes from; "lang" = that span's language code. Keep labels short (2-4 words).

Spans:
"""


def claude(spans):
    """LLM extraction with Claude. Sends the transcript text (never audio) to Anthropic."""
    import anthropic  # optional dependency: pip install anthropic
    payload = json.dumps([{"lang": l, "said": s, "english": e} for l, s, e in spans], ensure_ascii=False)
    response = anthropic.Anthropic().beta.messages.create(
        model=CLAUDE_MODEL, max_tokens=4000,
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",  # retry on a fallback model if declined
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": {
            "type": "object", "additionalProperties": False, "required": ["items"],
            "properties": {"items": {"type": "array", "items": _ITEM}}}}},
        messages=[{"role": "user", "content": _PROMPT + payload}])
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude declined this transcript")
    text = next(b.text for b in response.content if b.type == "text")
    return sorted(json.loads(text)["items"], key=lambda i: CATEGORIES.index(i["category"]))


def _claude_ready():
    try:
        import anthropic  # noqa: F401
    except ImportError:
        return "Install the anthropic package on the server"
    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        return "Set ANTHROPIC_API_KEY on the server"
    return None


ENGINES = {
    "lexicon": {"name": "Clinical lexicon", "external": False, "run": lexicon, "ready": lambda: None,
                "description": "Runs on this server. Every item points to the patient's own words."},
    "claude": {"name": "Claude", "external": True, "run": claude, "ready": _claude_ready,
               "description": f"LLM summary of the complaint ({CLAUDE_MODEL}). Sends the transcript text to Anthropic."},
}


if __name__ == "__main__":
    spans = [("gaa", "miyɛ", "I am"), ("en", "headache", "headache"), ("gaa", "kɛjɛ", "from"),
             ("en", "yesterday", "yesterday")]
    out = lexicon(spans)
    assert [i["label"] for i in out] == ["Headache", "Yesterday"], out
    out = lexicon([("en", "my chest feels tight when i walk", "my chest feels tight when i walk")])
    assert out[0]["category"] == "red_flag" and out[0]["label"] == "Chest pain / tightness", out
    out = lexicon([("gaa", "nbi yɛ", "my child has"), ("en", "fever and is not eating", "fever and is not eating")])
    assert out[0]["label"] == "Fever in a child" and {"Fever", "Poor appetite"} <= {i["label"] for i in out}, out
    out = lexicon([("gaa", "nkɔ", "i took"), ("en", "paracetamol", "paracetamol"),
                   ("en", "two tablets three times a day", "two tablets three times a day")])
    assert {"Paracetamol", "Tablets", "Three times a day"} <= {i["label"] for i in out}, out
    out = lexicon([("tw", "tirim yɛ me ya", "my mind hurts me"), ("en", "since yesterday", "since yesterday")])
    assert out[0]["label"] == "Headache" and out[0]["evidence"] == "tirim yɛ me ya", out
    assert "Pain" not in {i["label"] for i in out}, out
    out = lexicon([("en", "me trim", "me trim"), ("tw", "yɛ me ya", "please hurt me"), ("en", "since yesterday", "since yesterday")])
    assert out[0]["label"] == "Headache" and "Pain" not in {i["label"] for i in out}, out
    print("ok")
