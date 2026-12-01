import base64
import os

import httpx
from fastapi import HTTPException, UploadFile

from app.features import parse_json

MAX_IMG = 3 * 1024 * 1024  # 3 Mo bruts, environ 4 Mo en base64 (limite de l'API)


def mime_of(b: bytes):
    if b.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if b.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        return "image/webp"
    return None


def read_image(file: UploadFile):
    data = file.file.read(MAX_IMG + 1)
    if len(data) > MAX_IMG:
        raise HTTPException(status_code=413, detail="Image trop lourde (3 Mo maximum).")
    mime = mime_of(data)
    if not mime:
        raise HTTPException(status_code=400, detail="Envoie une photo au format JPEG, PNG ou WebP.")
    return data, mime


def vision_json(prompt: str, data: bytes, mime: str, max_tokens: int = 1800) -> dict:
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except Exception:
        pass
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise HTTPException(status_code=500, detail="Clé GROQ_API_KEY introuvable.")
    model = os.getenv("GROQ_VISION_MODEL", "qwen/qwen3.8-27b")
    url = f"data:{mime};base64," + base64.b64encode(data).decode()
    try:
        r = httpx.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={"model": model, "temperature": 0, "max_tokens": max_tokens,
                  "messages": [{"role": "user", "content": [
                      {"type": "text", "text": prompt},
                      {"type": "image_url", "image_url": {"url": url}}]}]},
            timeout=90)
        r.raise_for_status()
        return parse_json(r.json()["choices"][0]["message"]["content"] or "")
    except Exception as e:
        print("Vision :", e)
        down = any(k in str(e) for k in ("404", "429", "500", "502", "503", "504", "Connect", "Timeout", "timed out"))
        raise HTTPException(status_code=503 if down else 502,
                            detail=("Le service de lecture d'images est momentanément indisponible. Réessaie dans quelques minutes." if down
                                    else "La lecture de la photo n'a pas fonctionné. Réessaie avec une photo plus nette, bien éclairée, sans reflet."))