"""Carnet de suivi : le patient note ses mesures. Repères déterministes, aucun appel au modèle."""
import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app import auth
from app.db import connect, now_iso

router = APIRouter(prefix="/api/tracker")

METRICS = {
    "tension": {"two": True, "r1": (60, 260), "r2": (30, 160)},
    "glycemie": {"two": False, "r1": (0.2, 6.0)},
    "poids": {"two": False, "r1": (2, 400)},
    "temperature": {"two": False, "r1": (33, 43)},
    "pouls": {"two": False, "r1": (20, 250)},
}
MOMENTS = ("", "a_jeun", "apres_repas")


def ensure():
    with connect() as c:
        c.execute("CREATE TABLE IF NOT EXISTS tracker_entries (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                  "user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, metric TEXT NOT NULL, "
                  "v1 REAL NOT NULL, v2 REAL, moment TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '', "
                  "measured_at TEXT NOT NULL, created_at TEXT NOT NULL)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_trk_user ON tracker_entries(user_id, metric, measured_at)")


def assess(metric, v1, v2=None, moment=""):
    """Repères indicatifs. Renvoie (statut, message)."""
    if metric == "tension":
        v2 = v2 or 0
        if v1 >= 180 or v2 >= 120:
            return "urgent", ("Valeur très élevée. Repose-toi et mesure à nouveau après quelques minutes. Si elle reste ainsi, "
                              "ou si tu as mal à la tête, à la poitrine ou des troubles de la vision, appelle les secours (SAMU 141, 15).")
        if v1 >= 140 or v2 >= 90:
            return "haut", "Au-dessus du repère de 140/90. Une seule mesure ne suffit pas : parles-en à un médecin si cela se répète."
        if v1 < 90 or v2 < 60:
            return "bas", "En dessous des repères usuels. Si tu as des vertiges ou un malaise, consulte."
        return "normal", "Dans les repères usuels."
    if metric == "glycemie":
        if v1 < 0.7:
            return "bas", "En dessous du repère. Si tu as des sueurs, des tremblements ou un malaise, consulte rapidement."
        if moment == "a_jeun":
            if v1 >= 1.26:
                return "haut", "À jeun, au-dessus du repère. Parles-en à un médecin, surtout si cela se répète."
            if v1 > 1.10:
                return "haut", "À jeun, un peu au-dessus de 1,10 g/L. À surveiller et à discuter avec un médecin."
            return "normal", "À jeun, dans les repères usuels."
        return "info", "Les repères sont valables à jeun. Précise « à jeun » pour une comparaison."
    if metric == "temperature":
        if v1 >= 40:
            return "urgent", "Fièvre très élevée. Consulte rapidement, et appelle les secours en cas de confusion ou de difficulté à respirer."
        if v1 >= 38:
            return "haut", "Fièvre. Repose-toi, bois régulièrement, et consulte si elle dure ou s'aggrave."
        if v1 < 35:
            return "bas", "Température basse. Consulte si tu te sens mal."
        return "normal", "Pas de fièvre."
    if metric == "pouls":
        if v1 < 40 or v1 > 150:
            return "urgent", "Valeur très inhabituelle au repos. En cas de malaise, de douleur à la poitrine ou d'essoufflement, appelle les secours."
        if v1 > 100:
            return "haut", "Pouls rapide au repos. Si cela se répète ou avec un malaise, consulte."
        if v1 < 50:
            return "bas", "Pouls lent au repos. Si tu as des vertiges ou un malaise, consulte."
        return "normal", "Dans les repères usuels au repos."
    return "info", "Mesure enregistrée."


class EntryReq(BaseModel):
    metric: str
    v1: float
    v2: float | None = None
    moment: str = ""
    note: str = ""
    date: str = ""


def _out(r):
    st, msg = assess(r["metric"], r["v1"], r["v2"], r["moment"])
    return {"id": r["id"], "metric": r["metric"], "v1": r["v1"], "v2": r["v2"], "moment": r["moment"],
            "note": r["note"], "measured_at": r["measured_at"], "status": st, "message": msg}


@router.get("")
def list_entries(metric: str, user: dict = Depends(auth.current_user)):
    if metric not in METRICS:
        raise HTTPException(status_code=400, detail="Mesure inconnue.")
    ensure()
    with connect() as c:
        rows = c.execute("SELECT * FROM tracker_entries WHERE user_id = ? AND metric = ? "
                         "ORDER BY measured_at DESC, id DESC LIMIT 120", (user["id"], metric)).fetchall()
    return [_out(r) for r in reversed(rows)]


@router.post("")
def add_entry(req: EntryReq, user: dict = Depends(auth.current_user)):
    auth.rate_limit(f"trk|{user['id']}", 30, 60)
    m = METRICS.get(req.metric)
    if not m:
        raise HTTPException(status_code=400, detail="Mesure inconnue.")
    lo, hi = m["r1"]
    if not (lo <= req.v1 <= hi):
        raise HTTPException(status_code=400, detail="Valeur peu plausible : vérifie ce que tu as saisi.")
    v2 = None
    if m["two"]:
        if req.v2 is None:
            raise HTTPException(status_code=400, detail="Indique les deux valeurs (haute et basse).")
        lo2, hi2 = m["r2"]
        if not (lo2 <= req.v2 <= hi2) or req.v2 >= req.v1:
            raise HTTPException(status_code=400, detail="Valeurs peu plausibles : la première doit être la plus grande.")
        v2 = req.v2
    if req.moment not in MOMENTS:
        raise HTTPException(status_code=400, detail="Moment inconnu.")
    note = re.sub(r"[\x00-\x1f]", "", req.note).strip()[:120]
    when = now_iso()
    if req.date:
        try:
            d = datetime.strptime(req.date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Date invalide.")
        today = datetime.now(timezone.utc).date()
        if d > today:
            raise HTTPException(status_code=400, detail="La date ne peut pas être dans le futur.")
        if d != today:
            when = f"{d.isoformat()}T12:00:00+00:00"
    ensure()
    with connect() as c:
        c.execute("INSERT INTO tracker_entries (user_id, metric, v1, v2, moment, note, measured_at, created_at) "
                  "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (user["id"], req.metric, req.v1, v2, req.moment, note, when, now_iso()))
        r = c.execute("SELECT * FROM tracker_entries WHERE user_id = ? ORDER BY id DESC LIMIT 1", (user["id"],)).fetchone()
    return _out(r)


@router.delete("/{entry_id}")
def delete_entry(entry_id: int, user: dict = Depends(auth.current_user)):
    ensure()
    with connect() as c:
        n = c.execute("DELETE FROM tracker_entries WHERE id = ? AND user_id = ?", (entry_id, user["id"])).rowcount
    if not n:
        raise HTTPException(status_code=404, detail="Mesure introuvable.")
    return {"ok": True}
