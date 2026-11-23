import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app import auth
from app.db import connect, now_iso

router = APIRouter(prefix="/api/pro")
LICENSE_RE = re.compile(r"^[A-Za-z0-9 ./-]{3,40}$")


def ensure_schema():
    with connect() as c:
        cols = [r["name"] for r in c.execute("PRAGMA table_info(users)").fetchall()]
        if "license_no" not in cols:
            c.execute("ALTER TABLE users ADD COLUMN license_no TEXT NOT NULL DEFAULT ''")
        if "pro_requested_at" not in cols:
            c.execute("ALTER TABLE users ADD COLUMN pro_requested_at TEXT NOT NULL DEFAULT ''")


class Req(BaseModel):
    license_no: str


@router.get("/status")
def status(user: dict = Depends(auth.current_user)):
    with connect() as c:
        r = c.execute("SELECT license_no, pro_requested_at, pro_verified FROM users WHERE id = ?",
                      (user["id"],)).fetchone()
    return {"role": user.get("role"), "verified": bool(r["pro_verified"]),
            "license_no": r["license_no"], "requested_at": r["pro_requested_at"]}


@router.post("/request")
def request_pro(req: Req, user: dict = Depends(auth.current_user)):
    if user.get("role") != "medecin":
        raise HTTPException(status_code=403, detail="Réservé aux comptes médecin.")
    auth.rate_limit(f"pro|{user['id']}", 5, 3600)
    no = re.sub(r"\s+", " ", req.license_no).strip()
    if not LICENSE_RE.match(no):
        raise HTTPException(status_code=400, detail="Numéro invalide (3 à 40 caractères : lettres, chiffres, espace, / . -).")
    with connect() as c:
        c.execute("UPDATE users SET pro_verified = CASE WHEN license_no = ? THEN pro_verified ELSE 0 END, "
                  "license_no = ?, pro_requested_at = ? WHERE id = ?", (no, no, now_iso(), user["id"]))
    return {"ok": True}