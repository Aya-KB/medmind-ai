import json
import re
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app import auth
from app.db import connect, now_iso

router = APIRouter(prefix="/api/admin")


def require_admin(user: dict = Depends(auth.current_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Accès réservé aux administrateurs.")
    return user


# ---------- indexation ChromaDB (même collection que app/rag/ingest.py) ----------
def unindex(article_id: int) -> bool:
    try:
        from app.rag.ingest import collection
        collection.delete(where={"article_id": article_id})
        return True
    except Exception as e:
        print("Chroma (suppression) :", e)
        return False


def index(article_id: int, title: str, audience: str, paragraphs: list) -> bool:
    try:
        from app.rag.ingest import chunk, collection, model
        collection.delete(where={"article_id": article_id})
        text = title + ". " + " ".join(paragraphs)
        with connect() as _c:
            _r = _c.execute("SELECT source_name, source_url FROM articles WHERE id = ?", (article_id,)).fetchone()
        url = (_r["source_url"] if _r else "") or ""
        label = (f"{_r['source_name']} : {title}".replace(".", "") if _r and _r["source_name"] else f"Article : {title}")
        ids, docs, metas = [], [], []
        for j, c in enumerate(chunk(text)):
            if len(c) < 50:
                continue
            ids.append(f"article-{article_id}-c{j}")
            docs.append(c)
            metas.append({"source": label, "page": 1, "article_id": article_id,
                          "audience": audience, "url": url})
        if docs:
            embeddings = [e.tolist() for e in model.embed(docs)]
            collection.upsert(ids=ids, documents=docs, metadatas=metas, embeddings=embeddings)
        return True
    except Exception as e:
        print("Chroma (indexation) :", e)
        return False


def paragraphs_of(text: str) -> list:
    return [p.strip() for p in re.split(r"\n\s*\n", text.replace("\r\n", "\n")) if p.strip()]


# ---------- articles ----------
class ArticleReq(BaseModel):
    title: str
    category: str
    summary: str
    audience: str = "public"
    read_min: int = 3
    body: str


def clean(req: ArticleReq):
    title = req.title.strip()[:150]
    category = req.category.strip()[:40]
    summary = req.summary.strip()[:300]
    paras = paragraphs_of(req.body)
    if not title or not category or not summary or not paras:
        raise HTTPException(status_code=400, detail="Titre, catégorie, résumé et texte sont obligatoires.")
    if req.audience not in ("public", "pro"):
        raise HTTPException(status_code=400, detail="Audience invalide.")
    return title, category, summary, req.audience, max(1, min(req.read_min, 60)), paras


def row_out(r):
    return {"id": r["id"], "title": r["title"], "category": r["category"], "summary": r["summary"],
            "audience": r["audience"], "read_min": r["read_min"], "date": r["created_at"][:10],
            "body": "\n\n".join(json.loads(r["body"]))}


@router.get("/articles")
def list_all(_: dict = Depends(require_admin)):
    with connect() as c:
        rows = c.execute("SELECT * FROM articles ORDER BY created_at DESC, id DESC").fetchall()
    return [row_out(r) for r in rows]


@router.post("/articles")
def create(req: ArticleReq, _: dict = Depends(require_admin)):
    title, category, summary, audience, read_min, paras = clean(req)
    with connect() as c:
        aid = c.execute(
            "INSERT INTO articles (title, category, summary, audience, read_min, body, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (title, category, summary, audience, read_min, json.dumps(paras, ensure_ascii=False), now_iso())
        ).lastrowid
    return {"id": aid, "indexed": index(aid, title, audience, paras)}


@router.put("/articles/{article_id}")
def update(article_id: int, req: ArticleReq, _: dict = Depends(require_admin)):
    title, category, summary, audience, read_min, paras = clean(req)
    with connect() as c:
        if not c.execute("SELECT id FROM articles WHERE id = ?", (article_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Article introuvable.")
        c.execute("UPDATE articles SET title=?, category=?, summary=?, audience=?, read_min=?, body=? WHERE id=?",
                  (title, category, summary, audience, read_min, json.dumps(paras, ensure_ascii=False), article_id))
    return {"id": article_id, "indexed": index(article_id, title, audience, paras)}


@router.delete("/articles/{article_id}")
def delete(article_id: int, _: dict = Depends(require_admin)):
    with connect() as c:
        c.execute("DELETE FROM articles WHERE id = ?", (article_id,))
    return {"ok": True, "unindexed": unindex(article_id)}


@router.post("/reindex")
def reindex(_: dict = Depends(require_admin)):
    """Indexe (ou réindexe) tous les articles existants dans Chroma."""
    with connect() as c:
        rows = c.execute("SELECT * FROM articles").fetchall()
    ok = sum(1 for r in rows if index(r["id"], r["title"], r["audience"], json.loads(r["body"])))
    return {"total": len(rows), "indexed": ok}


# ---------- validation des médecins ----------
class VerifyReq(BaseModel):
    verified: bool


@router.get("/doctors")
def doctors(_: dict = Depends(require_admin)):
    with connect() as c:
        rows = c.execute("SELECT id, email, name, pro_verified, created_at, license_no FROM users "
                         "WHERE role = 'medecin' ORDER BY pro_verified, created_at DESC").fetchall()
    return [{"id": r["id"], "email": r["email"], "name": r["name"],
             "verified": bool(r["pro_verified"]), "date": r["created_at"][:10],
             "license_no": r["license_no"]} for r in rows]


@router.post("/users/{user_id}/verify")
def verify(user_id: int, req: VerifyReq, _: dict = Depends(require_admin)):
    with connect() as c:
        c.execute("UPDATE users SET pro_verified = ? WHERE id = ? AND role = 'medecin'",
                  (1 if req.verified else 0, user_id))
    return {"ok": True}



@router.get("/stats")
def stats(_: dict = Depends(require_admin)):
    from datetime import datetime, timedelta, timezone
    from app.db import connect
    now = datetime.now(timezone.utc)
    iso = lambda d: d.isoformat(timespec="seconds")
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today, d7 = iso(midnight), iso(now - timedelta(days=7))
    d14 = iso(midnight - timedelta(days=13))
    with connect() as c:
        one = lambda q, *a: c.execute(q, a).fetchone()[0]
        roles = {(r["role"] or "patient"): r["n"] for r in c.execute("SELECT role, COUNT(*) n FROM users GROUP BY role")}
        per_day = {r["d"]: r["n"] for r in c.execute(
            "SELECT substr(created_at,1,10) d, COUNT(*) n FROM messages WHERE role='user' AND created_at >= ? GROUP BY d", (d14,))}
        try:
            articles = one("SELECT COUNT(*) FROM articles")
        except Exception:
            articles = None
        data = {
            "users_total": one("SELECT COUNT(*) FROM users"),
            "roles": roles,
            "new_users_7d": one("SELECT COUNT(*) FROM users WHERE created_at >= ?", d7),
            "doctors_pending": one("SELECT COUNT(*) FROM users WHERE role='medecin' AND COALESCE(pro_verified,0)=0"),
            "conversations_total": one("SELECT COUNT(*) FROM conversations"),
            "conversations_today": one("SELECT COUNT(*) FROM conversations WHERE created_at >= ?", today),
            "questions_today": one("SELECT COUNT(*) FROM messages WHERE role='user' AND created_at >= ?", today),
            "questions_total": one("SELECT COUNT(*) FROM messages WHERE role='user'"),
            "emergencies_7d": one("SELECT COUNT(*) FROM messages WHERE role='assistant' AND created_at >= ? AND payload LIKE '%\"emergency\": true%'", d7),
            "emergencies_total": one("SELECT COUNT(*) FROM messages WHERE role='assistant' AND payload LIKE '%\"emergency\": true%'"),
            "active_sessions": one("SELECT COUNT(*) FROM sessions WHERE expires_at > ?", iso(now)),
            "articles": articles,
        }
    data["per_day"] = [{"day": (midnight - timedelta(days=i)).strftime("%Y-%m-%d"),
                        "n": per_day.get((midnight - timedelta(days=i)).strftime("%Y-%m-%d"), 0)}
                       for i in range(13, -1, -1)]
    return data


@router.get("/online")
def online(_: dict = Depends(require_admin)):
    from datetime import datetime, timedelta, timezone
    from app.db import connect
    now = datetime.now(timezone.utc)
    recent = (now - timedelta(minutes=5)).isoformat(timespec="seconds")
    with connect() as c:
        rows = c.execute(
            "SELECT u.id, u.name, u.email, u.role, s.created_at, COALESCE(s.last_seen, s.created_at) seen "
            "FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.expires_at > ? "
            "ORDER BY seen DESC LIMIT 100", (now.isoformat(timespec="seconds"),)).fetchall()
    return [{"id": r["id"], "name": r["name"], "email": r["email"], "role": r["role"] or "patient",
             "since": r["created_at"], "last_seen": r["seen"], "online": r["seen"] >= recent} for r in rows]
