import json
import re
import sqlite3
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import (BackgroundTasks, Depends, FastAPI, File, Form, HTTPException,
                     Request, Response, UploadFile)
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app import docs_chat
from app import pro
from app import docs_ai
from app import drugs_index
from app import admin, articles, features, prep, timeline, study, tracker, voice, watch, drug, polyglot, auth, memory
from app.agents.analyses import analyser
from app.agents.orchestrator import run
from app.rag.retriever import set_access
from app.polyglot import multilingual
from app.db import connect, init_db, norm_text, now_iso

MAX_PDF = 5 * 1024 * 1024
MAX_MSG = 2000
MAX_HISTORY = 10
NIVEAUX = {
    "patient": "Interlocuteur : grand public. Langage simple, sans jargon, oriente vers un médecin.",
    "etudiant": "Interlocuteur : étudiant en médecine. Tu peux utiliser la terminologie médicale et expliquer les mécanismes.",
    "medecin": "Interlocuteur : professionnel de santé. Réponse technique et concise.",
}
MAX_TITLE = 80


@asynccontextmanager
async def lifespan(_app):
    init_db()
    pro.ensure_schema()
    articles.ensure_schema()
    features.ensure_schema()
    study.ensure_schema()
    watch.ensure_schema()
    yield


app = FastAPI(title="MedMind IA API", lifespan=lifespan)
app.include_router(articles.router)
app.include_router(admin.router)
app.include_router(features.router)
app.include_router(timeline.router)
app.include_router(prep.router)
app.include_router(study.router)
app.include_router(watch.router)
app.include_router(voice.router)
app.include_router(drug.router)
app.include_router(polyglot.router)
app.include_router(drugs_index.router)
app.include_router(docs_ai.router)
app.include_router(pro.router)
app.include_router(tracker.router)
app.include_router(docs_chat.router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- modèles ----------
class RegisterReq(BaseModel):
    email: str
    password: str
    name: str = ""
    consent: bool = False
    role: str = "patient"


class LoginReq(BaseModel):
    email: str
    password: str


class ChatReq(BaseModel):
    conversation_id: Optional[int] = None
    message: str


class EditReq(BaseModel):
    message: str


class ConvPatch(BaseModel):
    title: Optional[str] = None
    pinned: Optional[bool] = None
    starred: Optional[bool] = None


class EnabledReq(BaseModel):
    enabled: bool


# ---------- utilitaires ----------
def public_user(row: dict) -> dict:
    return {"id": row["id"], "email": row["email"], "name": row["name"],
            "memory_enabled": bool(row["memory_enabled"]),
            "role": row.get("role", "patient"), "pro_verified": bool(row.get("pro_verified", 0))}


def make_title(msg: str) -> str:
    t = re.sub(r"\s+", " ", msg).strip()
    return t if len(t) <= 60 else t[:57].rstrip() + "..."


def owned_conversation(c, conv_id: int, user_id: int):
    row = c.execute("SELECT id, title, pinned, starred FROM conversations WHERE id = ? AND user_id = ?",
                    (conv_id, user_id)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Conversation introuvable.")
    return row


def conv_dict(row, snippet=None) -> dict:
    d = {"id": row["id"], "title": row["title"], "updated_at": row["updated_at"] if "updated_at" in row.keys() else None,
         "pinned": bool(row["pinned"]), "starred": bool(row["starred"])}
    if snippet:
        d["snippet"] = snippet
    return d


def make_snippet(text: str, nq: str) -> str:
    flat = re.sub(r"\s+", " ", text).strip()
    idx = norm_text(flat).find(nq)
    if idx < 0:
        return flat[:100]
    start, end = max(0, idx - 30), min(len(flat), idx + len(nq) + 60)
    return ("..." if start else "") + flat[start:end] + ("..." if end < len(flat) else "")


def read_history(c, conv_id: int, before_id: Optional[int] = None) -> list:
    """Derniers messages de la conversation (éventuellement ceux qui précèdent un message donné)."""
    if before_id is None:
        rows = c.execute("SELECT role, content FROM messages WHERE conversation_id = ? "
                         "ORDER BY id DESC LIMIT ?", (conv_id, MAX_HISTORY)).fetchall()
    else:
        rows = c.execute("SELECT role, content FROM messages WHERE conversation_id = ? AND id < ? "
                         "ORDER BY id DESC LIMIT ?", (conv_id, before_id, MAX_HISTORY)).fetchall()
    history = [dict(r) for r in reversed(rows)]
    while history and history[0]["role"] == "assistant":
        history.pop(0)
    return history


def save_exchange(c, user_id: int, conv_id, title: str, user_text: str, answer: str, payload: dict):
    """Enregistre la question et la réponse. Renvoie (conversation, id question, id réponse)."""
    ts = now_iso()
    if conv_id is None:
        conv_id = c.execute(
            "INSERT INTO conversations (user_id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (user_id, title, ts, ts)).lastrowid
    user_mid = c.execute("INSERT INTO messages (conversation_id, role, content, created_at) VALUES (?, 'user', ?, ?)",
                         (conv_id, user_text, ts)).lastrowid
    bot_mid = c.execute("INSERT INTO messages (conversation_id, role, content, payload, created_at) "
                        "VALUES (?, 'assistant', ?, ?, ?)",
                        (conv_id, answer, json.dumps(payload, ensure_ascii=False), ts)).lastrowid
    c.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (ts, conv_id))
    return conv_id, user_mid, bot_mid


def payload_of(result: dict) -> dict:
    return {k: result.get(k) for k in ("emergency", "categories", "niveau", "specialite", "questions", "sources", "why", "suggestions", "polyglot")}


def check_message(text: str) -> str:
    msg = text.strip()
    if not msg:
        raise HTTPException(status_code=400, detail="Message vide.")
    if len(msg) > MAX_MSG:
        raise HTTPException(status_code=400, detail=f"Message trop long ({MAX_MSG} caractères maximum).")
    return msg


NIVEAUX = {
    "patient": "Interlocuteur : grand public. Langage simple, sans jargon, oriente vers un médecin.",
    "etudiant": "Interlocuteur : étudiant en médecine. Tu peux utiliser la terminologie médicale et expliquer les mécanismes.",
    "medecin": "Interlocuteur : professionnel de santé. Réponse technique et concise.",
}


def role_profil(user: dict) -> str:
    role = user.get("role", "patient")
    if role == "medecin" and not user.get("pro_verified"):
        role = "etudiant"  # médecin non vérifié : pas de mode pro
    base = memory.profil_texte(user["id"], user["memory_enabled"]) or ""
    return (base + "\n" + NIVEAUX.get(role, NIVEAUX["patient"])).strip()

def run_agents(messages: list, user: dict) -> dict:
    try:
        from app.spell import prepare
        messages, note = prepare(messages)
        result = (set_access(user), multilingual(messages, role_profil(user), user))[1]
        if (note and isinstance(result, dict) and not result.get('emergency') and not result.get('smalltalk')
                and 'pas trouvé' not in (result.get('answer') or '')):
            result['answer'] = note + '\n\n' + (result.get('answer') or '')
        if (isinstance(result, dict) and not result.get("emergency") and not result.get("suggestions")
                and not result.get("questions") and not result.get("smalltalk")
                and "sort de mon domaine" not in (result.get("answer") or "")
                and "pas trouvé" not in (result.get("answer") or "")):
            last = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
            ans = result.get("answer") or ""
            if last and len(ans) > 40:
                from app.rag.grounded import suggest_questions
                result["suggestions"] = suggest_questions(last, ans)
        return result
    except Exception:
        raise HTTPException(status_code=500, detail="Le service a rencontré une erreur. Réessaie dans un instant.")


# ---------- santé ----------
@app.get("/api/health")
def health():
    return {"status": "ok"}


# ---------- authentification ----------
@app.post("/api/auth/register")
def register(req: RegisterReq, response: Response):
    email = req.email.strip().lower()
    if len(email) > 254 or not auth.EMAIL_RE.match(email):
        raise HTTPException(status_code=400, detail="Adresse e-mail invalide.")
    if len(req.password) < 8:
        raise HTTPException(status_code=400, detail="Le mot de passe doit contenir au moins 8 caractères.")
    if len(req.password) > 128:
        raise HTTPException(status_code=400, detail="Le mot de passe est trop long (128 caractères maximum).")
    if not req.consent:
        raise HTTPException(status_code=400, detail="Tu dois accepter les conditions pour créer un compte.")
    name = re.sub(r"[\x00-\x1f]", "", req.name).strip()[:60]
    pw_hash = auth.hash_password(req.password)
    role = req.role if req.role in ("patient", "etudiant") else "patient"
    ts = now_iso()
    try:
        with connect() as c:
            user_id = c.execute(
                "INSERT INTO users (email, name, password_hash, consent_at, created_at, role) VALUES (?, ?, ?, ?, ?, ?)",
                (email, name, pw_hash, ts, ts, role)).lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Un compte existe déjà avec cette adresse e-mail.")
    auth.create_session(user_id, response)
    return {"user": {"id": user_id, "email": email, "name": name, "memory_enabled": True, "role": role, "pro_verified": False}}


@app.post("/api/auth/login")
def login(req: LoginReq, response: Response):
    email = req.email.strip().lower()
    key = "login|" + email
    auth.throttle_check(key)
    user_id = auth.check_credentials(email, req.password)
    if user_id is None:
        auth.throttle_fail(key)
        raise HTTPException(status_code=401, detail="E-mail ou mot de passe incorrect.")
    auth.throttle_reset(key)
    auth.create_session(user_id, response)
    with connect() as c:
        row = c.execute("SELECT id, email, name, memory_enabled, role, pro_verified FROM users WHERE id = ?", (user_id,)).fetchone()
    return {"user": public_user(dict(row))}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response):
    auth.destroy_session(request, response)
    return {"ok": True}


@app.get("/api/auth/me")
def me(user: dict = Depends(auth.current_user)):
    return {"user": public_user(user)}


# ---------- conversations ----------
@app.get("/api/conversations")
def list_conversations(q: Optional[str] = None, user: dict = Depends(auth.current_user)):
    nq = norm_text((q or "").strip())[:100]
    with connect() as c:
        if not nq:
            rows = c.execute(
                "SELECT id, title, updated_at, pinned, starred FROM conversations WHERE user_id = ? "
                "ORDER BY pinned DESC, updated_at DESC, id DESC LIMIT 100", (user["id"],)).fetchall()
            return [conv_dict(r) for r in rows]
        like = "%" + nq.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        rows = c.execute(
            r"""SELECT c.id, c.title, c.updated_at, c.pinned, c.starred,
                   (SELECT m.content FROM messages m WHERE m.conversation_id = c.id
                      AND norm(m.content) LIKE ? ESCAPE '\' ORDER BY m.id LIMIT 1) AS hit
                FROM conversations c
                WHERE c.user_id = ? AND (norm(c.title) LIKE ? ESCAPE '\' OR EXISTS
                   (SELECT 1 FROM messages m WHERE m.conversation_id = c.id AND norm(m.content) LIKE ? ESCAPE '\'))
                ORDER BY c.pinned DESC, c.updated_at DESC, c.id DESC LIMIT 100""",
            (like, user["id"], like, like)).fetchall()
    out = []
    for r in rows:
        title_match = nq in norm_text(r["title"])
        out.append(conv_dict(r, None if title_match or not r["hit"] else make_snippet(r["hit"], nq)))
    return out


@app.get("/api/conversations/{conv_id}")
def get_conversation(conv_id: int, user: dict = Depends(auth.current_user)):
    with connect() as c:
        conv = owned_conversation(c, conv_id, user["id"])
        rows = c.execute("SELECT id, role, content, payload FROM messages WHERE conversation_id = ? ORDER BY id",
                         (conv_id,)).fetchall()
    messages = []
    for r in rows:
        m = {"id": r["id"], "role": r["role"], "content": r["content"]}
        if r["role"] == "assistant":
            m["answer"] = r["content"]
            if r["payload"]:
                m.update(json.loads(r["payload"]))
        messages.append(m)
    return {"id": conv["id"], "title": conv["title"], "pinned": bool(conv["pinned"]),
            "starred": bool(conv["starred"]), "messages": messages}


@app.patch("/api/conversations/{conv_id}")
def update_conversation(conv_id: int, req: ConvPatch, user: dict = Depends(auth.current_user)):
    sets, params = [], []
    if req.title is not None:
        title = re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f]", " ", req.title)).strip()
        if not title:
            raise HTTPException(status_code=400, detail="Le titre ne peut pas être vide.")
        if len(title) > MAX_TITLE:
            raise HTTPException(status_code=400, detail=f"Titre trop long ({MAX_TITLE} caractères maximum).")
        sets.append("title = ?")
        params.append(title)
    if req.pinned is not None:
        sets.append("pinned = ?")
        params.append(1 if req.pinned else 0)
    if req.starred is not None:
        sets.append("starred = ?")
        params.append(1 if req.starred else 0)
    if not sets:
        raise HTTPException(status_code=400, detail="Rien à modifier.")
    with connect() as c:
        owned_conversation(c, conv_id, user["id"])
        c.execute(f"UPDATE conversations SET {', '.join(sets)} WHERE id = ?", (*params, conv_id))
        row = c.execute("SELECT id, title, updated_at, pinned, starred FROM conversations WHERE id = ?",
                        (conv_id,)).fetchone()
    return conv_dict(row)


@app.delete("/api/conversations/{conv_id}")
def delete_conversation(conv_id: int, user: dict = Depends(auth.current_user)):
    with connect() as c:
        owned_conversation(c, conv_id, user["id"])
        c.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
    return {"ok": True}


# ---------- chat ----------
@app.post("/api/chat")
def chat(req: ChatReq, background: BackgroundTasks, user: dict = Depends(auth.current_user)):
    auth.rate_limit(f"chat|{user['id']}", 20, 60)
    msg = check_message(req.message)

    history, title = [], None
    if req.conversation_id is not None:
        with connect() as c:
            conv = owned_conversation(c, req.conversation_id, user["id"])
            title = conv["title"]
            history = read_history(c, conv["id"])

    result = run_agents(history + [{"role": "user", "content": msg}], user)

    with connect() as c:
        if req.conversation_id is None:
            title = make_title(msg)
        conv_id, user_mid, bot_mid = save_exchange(c, user["id"], req.conversation_id, title, msg,
                                                    result["answer"], payload_of(result))

    if user["memory_enabled"] and (result.get("niveau") is not None or result.get("questions")):
        background.add_task(memory.extraire_et_stocker, user["id"], msg)

    return {**result, "conversation_id": conv_id, "title": title,
            "user_message_id": user_mid, "assistant_message_id": bot_mid}


@app.post("/api/conversations/{conv_id}/messages/{msg_id}/edit")
def edit_message(conv_id: int, msg_id: int, req: EditReq, background: BackgroundTasks,
                 user: dict = Depends(auth.current_user)):
    """Modifie un message envoyé : les messages suivants sont remplacés par une nouvelle réponse."""
    auth.rate_limit(f"chat|{user['id']}", 20, 60)
    msg = check_message(req.message)
    with connect() as c:
        conv = owned_conversation(c, conv_id, user["id"])
        target = c.execute("SELECT id, role, content FROM messages WHERE id = ? AND conversation_id = ?",
                           (msg_id, conv_id)).fetchone()
        if not target or target["role"] != "user":
            raise HTTPException(status_code=404, detail="Message introuvable ou non modifiable.")
        history = read_history(c, conv_id, before_id=msg_id)
        first = c.execute("SELECT MIN(id) AS first_id FROM messages WHERE conversation_id = ?",
                          (conv_id,)).fetchone()["first_id"] == msg_id

    result = run_agents(history + [{"role": "user", "content": msg}], user)

    title = conv["title"]
    with connect() as c:
        c.execute("DELETE FROM messages WHERE conversation_id = ? AND id >= ?", (conv_id, msg_id))
        if first and title == make_title(target["content"]):
            title = make_title(msg)  # le titre automatique suit le premier message
            c.execute("UPDATE conversations SET title = ? WHERE id = ?", (title, conv_id))
        _, user_mid, bot_mid = save_exchange(c, user["id"], conv_id, title, msg, result["answer"], payload_of(result))

    if user["memory_enabled"] and (result.get("niveau") is not None or result.get("questions")):
        background.add_task(memory.extraire_et_stocker, user["id"], msg)

    return {**result, "conversation_id": conv_id, "title": title,
            "user_message_id": user_mid, "assistant_message_id": bot_mid}


# ---------- analyse de bilan ----------
@app.post("/api/analyze")
def analyze(file: UploadFile = File(...), conversation_id: Optional[int] = Form(None),
            user: dict = Depends(auth.current_user)):
    auth.rate_limit(f"analyze|{user['id']}", 5, 60)
    data = file.file.read(MAX_PDF + 1)
    if len(data) > MAX_PDF:
        raise HTTPException(status_code=413, detail="Fichier trop volumineux (5 Mo maximum).")
    if not data.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="Seuls les fichiers PDF sont acceptés.")
    title = None
    if conversation_id is not None:
        with connect() as c:
            title = owned_conversation(c, conversation_id, user["id"])["title"]
    try:
        result = analyser(data)
    except Exception:
        raise HTTPException(status_code=500, detail="Le service a rencontré une erreur. Réessaie dans un instant.")
    if not result.get("ok"):
        return result

    nb = len(result["valeurs"])
    resume = f"J'ai analysé le bilan : {nb} analyses lues, {result['nb_anormales']} hors des normes du document."
    nom = re.sub(r"[\x00-\x1f]", "", (file.filename or "bilan.pdf").replace("\\", "/").split("/")[-1])[:80]
    with connect() as c:
        if conversation_id is None:
            title = "Analyse de bilan"
        conv_id, user_mid, bot_mid = save_exchange(c, user["id"], conversation_id, title, f"Bilan envoyé : {nom}",
                                                    resume, {"analysis": result})
    return {**result, "resume": resume, "conversation_id": conv_id, "title": title,
            "user_message_id": user_mid, "assistant_message_id": bot_mid}


# ---------- mémoire ----------
@app.get("/api/memories")
def get_memories(user: dict = Depends(auth.current_user)):
    return {"enabled": user["memory_enabled"], "items": memory.lister(user["id"])}


@app.put("/api/memories/enabled")
def set_memory_enabled(req: EnabledReq, user: dict = Depends(auth.current_user)):
    with connect() as c:
        c.execute("UPDATE users SET memory_enabled = ? WHERE id = ?", (1 if req.enabled else 0, user["id"]))
    return {"enabled": req.enabled}


@app.delete("/api/memories/{memory_id}")
def delete_memory(memory_id: int, user: dict = Depends(auth.current_user)):
    with connect() as c:
        c.execute("DELETE FROM memories WHERE id = ? AND user_id = ?", (memory_id, user["id"]))
    return {"ok": True}


@app.delete("/api/memories")
def clear_memories(user: dict = Depends(auth.current_user)):
    with connect() as c:
        c.execute("DELETE FROM memories WHERE user_id = ?", (user["id"],))
    return {"ok": True}
