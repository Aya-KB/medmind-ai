"""Mémoire à long terme : faits de santé DURABLES que la personne déclare elle-même.
Visible, désactivable et supprimable par l'utilisateur."""
import re

from app.db import connect, now_iso
from app.llm import chat_json

MAX_MEMOIRES = 20
SAFE_FACT = re.compile(r"^[\w\s'’,.;:()%/+-]+$")

SYSTEM = """Tu extrais des informations de santé DURABLES que l'utilisateur donne à propos de LUI-MÊME.
Règles strictes :
- Garde uniquement : âge, sexe, maladies chroniques, antécédents importants, allergies, grossesse, traitements au long cours.
- Ignore les symptômes du moment, les questions, et tout ce qui concerne une autre personne (enfant, parent, ami).
- Ignore les idées suicidaires et les crises psychologiques : ne les mémorise jamais.
- Recopie seulement ce qui est écrit, sans interpréter ni déduire.
- Chaque fait est une phrase courte (moins de 100 caractères), par exemple "Diabétique de type 2", "Allergique à la pénicilline" ou "Âge déclaré : 28 ans".
- Si rien n'est à retenir, renvoie une liste vide.
Réponds UNIQUEMENT en JSON : {"faits": ["..."]}"""


def _norm(texte: str) -> str:
    return re.sub(r"\s+", " ", texte.lower()).strip()


def lister(user_id: int) -> list:
    with connect() as c:
        rows = c.execute(
            "SELECT id, content, created_at FROM memories WHERE user_id = ? ORDER BY id", (user_id,)
        ).fetchall()
    return [dict(r) for r in rows]


def profil_texte(user_id: int, enabled: bool) -> str:
    if not enabled:
        return ""
    return "\n".join("- " + m["content"] for m in lister(user_id)[-MAX_MEMOIRES:])


def extraire_et_stocker(user_id: int, message: str) -> None:
    """Tâche de fond : ne doit JAMAIS faire échouer ni retarder la réponse."""
    try:
        with connect() as c:
            row = c.execute("SELECT memory_enabled FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row or not row["memory_enabled"]:
            return
        data = chat_json(SYSTEM, [{"role": "user", "content": message[:2000]}])
        faits = data.get("faits") if isinstance(data, dict) else None
        if not isinstance(faits, list):
            return
        with connect() as c:
            existants = {_norm(r["content"]) for r in c.execute(
                "SELECT content FROM memories WHERE user_id = ?", (user_id,))}
            total = len(existants)
            for f in faits[:3]:
                if not isinstance(f, str):
                    continue
                f = re.sub(r"\s+", " ", f).strip()
                if not (3 <= len(f) <= 140) or not SAFE_FACT.match(f):
                    continue
                if _norm(f) in existants or total >= MAX_MEMOIRES:
                    continue
                c.execute("INSERT INTO memories (user_id, content, created_at) VALUES (?, ?, ?)",
                          (user_id, f, now_iso()))
                existants.add(_norm(f))
                total += 1
    except Exception:
        pass
