import os
import re

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app import auth
from app.agents.orchestrator import run
from app.agents.triage import PREFIXE_QUESTIONS_AR
from app.features import llm, parse_json
from app.guardrails.emergency import detecter_urgence
from app.voice import FROM_FR, TARGETS, TO_FR, _digits
from app.darija_guard import GLOSSAIRE, UNSURE_AR, body_mismatch

router = APIRouter(prefix="/api/voice")
MAX_AUDIO = 10 * 1024 * 1024

ARABIC = re.compile(r"[\u0600-\u06FF]")
ARABIZI = re.compile(r"\b(?=[a-z0-9]*[a-z])(?=[a-z0-9]*[3579])[a-z0-9]{3,}\b", re.I)
DARIJA_WORDS = re.compile(
    r"\b(wach|wash|bghit|bghiti|chno|chnou|mchit|dyal|diyal|bzaf|daba|wja3|wjaa3|rasi|kanhess|kanhes|"
    r"mazal|mrid|mridda|3andi|3ndi|3endi|ma3ndi|3lach|fach|7ta)\b", re.I)


def needs_translation(text: str) -> bool:
    return bool(ARABIC.search(text) or DARIJA_WORDS.search(text) or ARABIZI.search(text))


def _to_local(text: str, target: str):
    """Traduit vers l'arabe/darija. Refuse la traduction si elle change un chiffre."""
    try:
        out = llm(FROM_FR.replace("{target}", TARGETS[target]),
                  "TEXTE :\n<<<\n" + text + "\n>>>", max_tokens=2500).strip()
    except Exception:
        return None
    return out if out and _digits(out) <= _digits(text) else None


def multilingual(messages: list, profil: str, user: dict) -> dict:
    """Comme run(), mais comprend et répond en darija/arabe sans que l'utilisateur ait à le préciser."""
    last = messages[-1]["content"] if messages and messages[-1]["role"] == "user" else ""
    if not last or not needs_translation(last):
        return run(messages, profil)
    try:
        d = parse_json(llm(TO_FR + GLOSSAIRE, "MESSAGE :\n<<<\n" + last[:1500] + "\n>>>", max_tokens=1200))
        fr = re.sub(r"\s+", " ", str(d.get("fr") or "")).strip()[:1500]
        lang = d.get("lang")
    except Exception:
        return run(messages, profil)
    if not fr or lang not in ("darija", "arabe"):
        return run(messages, profil)          # français, anglais... : on ne touche à rien
    target = "arabe" if lang == "arabe" else "darija"

    e0 = detecter_urgence(last)               # règles arabes et darija sur le texte d'origine
    if e0.get("urgence"):
        cats = [str(c) for c in e0["categories"]]
        result = {"answer": e0["message"], "emergency": True, "categories": cats, "niveau": 1,
                  "specialite": "Urgences", "questions": [], "sources": [],
                  "why": {"type": "garde_fou", "categories": cats}}
    else:
        if body_mismatch(last, fr):
            return {"answer": UNSURE_AR, "emergency": False, "categories": [], "niveau": None, "specialite": None,
                    "questions": [], "sources": [], "smalltalk": True}
        result = run(messages[:-1] + [{"role": "user", "content": fr}], profil)
    answer_fr = result["answer"]

    qs = [q for q in (result.get("questions") or []) if isinstance(q, str)]
    if qs:
        body = _to_local("\n".join("- " + q for q in qs), target)
        local = (PREFIXE_QUESTIONS_AR + "\n" + body) if body else None
    else:
        local = _to_local(answer_fr, target)

    out = dict(result)
    out["answer"] = local or answer_fr
    out["polyglot"] = {"lang": lang, "user_fr": fr, "answer_fr": answer_fr if local else None,
                       "warning": local is None}
    return out


@router.post("/transcribe")
def transcribe(file: UploadFile = File(...), user: dict = Depends(auth.current_user)):
    auth.rate_limit(f"stt|{user['id']}", 12, 60)
    data = file.file.read(MAX_AUDIO + 1)
    if len(data) > MAX_AUDIO:
        raise HTTPException(status_code=413, detail="Enregistrement trop long.")
    if len(data) < 1500:
        raise HTTPException(status_code=400, detail="Enregistrement trop court.")
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except Exception:
        pass
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise HTTPException(status_code=500, detail="Clé GROQ_API_KEY introuvable.")
    try:
        r = httpx.post(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {key}"},
            files={"file": (file.filename or "audio.webm", data, file.content_type or "audio/webm")},
            data={"model": os.getenv("GROQ_STT_MODEL", "whisper-large-v3"),
                  "response_format": "verbose_json", "temperature": "0"},
            timeout=60)
        r.raise_for_status()
        j = r.json()
    except Exception as e:
        print("Transcription :", e)
        raise HTTPException(status_code=502, detail="La transcription n'a pas fonctionné. Réessaie ou écris ton message.")
    text = (j.get("text") or "").strip()
    segs = j.get("segments") or []
    if segs and all((s.get("no_speech_prob") or 0) > 0.6 for s in segs):
        text = ""                              # silence : évite les phrases inventées par le modèle
    return {"text": text[:1500]}