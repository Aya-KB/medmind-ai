import json
import re
import unicodedata

from fastapi import APIRouter, Depends

from app import auth
from app.db import connect

router = APIRouter(prefix="/api/timeline")


def _key(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _fmt(x):
    return "" if x is None else f"{x:g}"


def norme(p):
    lo, hi = p.get("ref_min"), p.get("ref_max")
    if lo is not None and hi is not None:
        return f"{_fmt(lo)} - {_fmt(hi)}"
    if hi is not None:
        return f"< {_fmt(hi)}"
    if lo is not None:
        return f"> {_fmt(lo)}"
    return "non indiquée"


def trend_text(points):
    vals = [p["value"] for p in points]
    if len(vals) < 2:
        return "Un seul résultat pour l'instant : la tendance apparaîtra au prochain bilan."
    a, b = vals[-2], vals[-1]
    if a == b:
        txt = "stable depuis le bilan précédent"
    else:
        pct = f" de {abs((b - a) / a * 100):.0f} %" if a else ""
        txt = ("en hausse" if b > a else "en baisse") + pct + " depuis le bilan précédent"
    n = len(vals)
    if n >= 3:
        if all(vals[i] < vals[i + 1] for i in range(n - 1)):
            txt += f" ; en hausse sur {n} bilans consécutifs"
        elif all(vals[i] > vals[i + 1] for i in range(n - 1)):
            txt += f" ; en baisse sur {n} bilans consécutifs"
    return txt[0].upper() + txt[1:] + "."


def build_series(user_id: int):
    with connect() as c:
        rows = c.execute(
            "SELECT m.id, m.payload, m.created_at FROM messages m "
            "JOIN conversations cv ON cv.id = m.conversation_id "
            "WHERE cv.user_id = ? AND m.role = 'assistant' AND m.payload LIKE ? "
            "ORDER BY m.created_at, m.id", (user_id, '%"analysis"%')).fetchall()
    groups = {}
    for r in rows:
        try:
            a = (json.loads(r["payload"]) or {}).get("analysis")
            valeurs = a.get("valeurs") if isinstance(a, dict) else None
        except Exception:
            continue
        if not isinstance(valeurs, list):
            continue
        for v in valeurs:
            try:
                value = float(v["value"] if "value" in v else v["valeur"])
                name = str(v["nom"]).strip()
            except Exception:
                continue
            unit = str(v.get("unite") or "").strip()
            g = groups.setdefault((_key(name), _key(unit)), {"name": name, "unit": unit, "points": []})
            g["name"], g["unit"] = name, unit
            p = {"date": r["created_at"][:10], "value": value, "ref_min": v.get("ref_min"),
                 "ref_max": v.get("ref_max"), "statut": v.get("statut") or "inconnu"}
            if not any(q["date"] == p["date"] and q["value"] == p["value"] for q in g["points"]):
                g["points"].append(p)
    series = []
    for g in groups.values():
        g["trend"] = trend_text(g["points"])
        g["last_statut"] = g["points"][-1]["statut"]
        g["norme"] = norme(g["points"][-1])
        series.append(g)
    series.sort(key=lambda s: (s["last_statut"] not in ("bas", "élevé"), -len(s["points"]), s["name"]))
    return series[:40]


@router.get("")
def timeline(user: dict = Depends(auth.current_user)):
    return {"series": build_series(user["id"])}