import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from app import auth
from app.db import connect, now_iso

router = APIRouter(prefix="/api/articles")

ROLES = ("patient", "etudiant", "medecin")

SEED = [
    ("Hypertension : les facteurs de risque à connaître", "Cardiologie",
     "Âge, sel, sédentarité, stress : ce qui fait monter la tension.", "public", 4,
     ["L'hypertension artérielle est souvent silencieuse.",
      "Les principaux facteurs : âge, antécédents, excès de sel, surpoids, sédentarité, alcool, tabac.",
      "Seul un médecin peut décider d'un traitement."]),
    ("Diabète de type 2 : prévenir plutôt que subir", "Endocrinologie",
     "Alimentation, activité physique et dépistage.", "public", 5,
     ["Le diabète de type 2 est lié à une résistance à l'insuline.",
      "Activité régulière et alimentation équilibrée réduisent nettement le risque.",
      "Dépistage : glycémie à jeun, HbA1c."]),
    ("Lecture critique d'un essai clinique", "Recherche",
     "Biais, puissance, critères de jugement : les bases pour étudiants et soignants.", "pro", 8,
     ["Vérifiez d'abord la question PICO et le critère de jugement principal.",
      "Évaluez la randomisation, l'aveugle et le suivi des perdus de vue.",
      "Distinguez significativité statistique et pertinence clinique."]),
]


def ensure_schema():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL, category TEXT NOT NULL, summary TEXT NOT NULL,
            audience TEXT NOT NULL DEFAULT 'public',
            read_min INTEGER NOT NULL DEFAULT 3,
            body TEXT NOT NULL, created_at TEXT NOT NULL)""")
        cols = [r["name"] for r in c.execute("PRAGMA table_info(users)").fetchall()]
        if "role" not in cols:
            c.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'patient'")
        if "pro_verified" not in cols:
            c.execute("ALTER TABLE users ADD COLUMN pro_verified INTEGER NOT NULL DEFAULT 0")
        acols = [r["name"] for r in c.execute("PRAGMA table_info(articles)").fetchall()]
        if "source_name" not in acols:
            c.execute("ALTER TABLE articles ADD COLUMN source_name TEXT NOT NULL DEFAULT ''")
        if "source_url" not in acols:
            c.execute("ALTER TABLE articles ADD COLUMN source_url TEXT NOT NULL DEFAULT ''")
        if c.execute("SELECT COUNT(*) AS n FROM articles").fetchone()["n"] == 0:
            for t, cat, s, aud, rd, body in SEED:
                c.execute("INSERT INTO articles (title, category, summary, audience, read_min, body, created_at) "
                          "VALUES (?, ?, ?, ?, ?, ?, ?)",
                          (t, cat, s, aud, rd, json.dumps(body, ensure_ascii=False), now_iso()))


def can_see_pro(user_id: int) -> bool:
    """Étudiant : accès direct. Médecin : seulement une fois vérifié."""
    with connect() as c:
        r = c.execute("SELECT role, pro_verified FROM users WHERE id = ?", (user_id,)).fetchone()
    return bool(r) and (r["role"] in ("etudiant", "admin") or (r["role"] == "medecin" and r["pro_verified"] == 1))


def card(r):
    return {"id": r["id"], "title": r["title"], "category": r["category"], "summary": r["summary"],
            "audience": r["audience"], "read": r["read_min"], "date": r["created_at"][:10],
            "source_name": r["source_name"], "source_url": r["source_url"]}


@router.get("")
def list_articles(q: Optional[str] = None, category: Optional[str] = None,
                  user: dict = Depends(auth.current_user)):
    sql, args = "SELECT * FROM articles WHERE 1=1", []
    if not can_see_pro(user["id"]):
        sql += " AND audience = 'public'"
    if category and category != "Tous":
        sql += " AND category = ?"
        args.append(category)
    if q and q.strip():
        like = f"%{q.strip()[:80]}%"
        sql += " AND (title LIKE ? OR summary LIKE ?)"
        args += [like, like]
    sql += " ORDER BY created_at DESC, id DESC LIMIT 100"
    with connect() as c:
        rows = c.execute(sql, args).fetchall()
    return [card(r) for r in rows]


@router.get("/categories")
def categories(user: dict = Depends(auth.current_user)):
    with connect() as c:
        where = "" if can_see_pro(user["id"]) else " WHERE audience = 'public'"
        rows = c.execute("SELECT DISTINCT category FROM articles" + where + " ORDER BY category").fetchall()
    return ["Tous"] + [r["category"] for r in rows]


@router.get("/{article_id}")
def get_article(article_id: int, user: dict = Depends(auth.current_user)):
    with connect() as c:
        r = c.execute("SELECT * FROM articles WHERE id = ?", (article_id,)).fetchone()
    if not r or (r["audience"] == "pro" and not can_see_pro(user["id"])):
        raise HTTPException(status_code=404, detail="Article introuvable.")
    return {**card(r), "body": json.loads(r["body"])}