"""Authentification : mots de passe hachés (PBKDF2-SHA256), sessions côté serveur,
cookie HttpOnly. Aucune dépendance externe."""
import hashlib
import hmac
import os
import re
import secrets
import time
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, Request, Response

from app.db import connect, now_iso

COOKIE = "medmind_session"
SESSION_DAYS = 14
PBKDF2_ITER = 600_000
# En production (HTTPS), mettre COOKIE_SECURE=1
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "0") == "1"
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITER)
    return f"pbkdf2_sha256${PBKDF2_ITER}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _algo, iters, salt_hex, hash_hex = stored.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iters))
        return hmac.compare_digest(dk.hex(), hash_hex)
    except Exception:
        return False


# Hachage factice : on fait le même travail si l'e-mail n'existe pas (évite de révéler quels comptes existent)
_DUMMY_HASH = hash_password("mot-de-passe-factice")


def _sha(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(user_id: int, response: Response) -> None:
    token = secrets.token_urlsafe(32)
    expires = (datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)).isoformat(timespec="seconds")
    with connect() as c:
        c.execute("DELETE FROM sessions WHERE expires_at < ?", (now_iso(),))
        c.execute(
            "INSERT INTO sessions (user_id, token_hash, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (user_id, _sha(token), now_iso(), expires),
        )
    response.set_cookie(
        COOKIE, token, max_age=SESSION_DAYS * 86400, httponly=True,
        samesite="lax", secure=COOKIE_SECURE, path="/",
    )


def destroy_session(request: Request, response: Response) -> None:
    token = request.cookies.get(COOKIE)
    if token:
        with connect() as c:
            c.execute("DELETE FROM sessions WHERE token_hash = ?", (_sha(token),))
    response.delete_cookie(COOKIE, path="/")


def current_user(request: Request) -> dict:
    """Dépendance FastAPI : renvoie l'utilisateur connecté ou répond 401."""
    token = request.cookies.get(COOKIE)
    if not token:
        raise HTTPException(status_code=401, detail="Non connecté.")
    with connect() as c:
        row = c.execute(
            "SELECT u.id, u.email, u.name, u.memory_enabled, u.role, u.pro_verified FROM sessions s "
            "JOIN users u ON u.id = s.user_id WHERE s.token_hash = ? AND s.expires_at > ?",
            (_sha(token), now_iso()),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="Session expirée. Reconnecte-toi.")
    try:
        from datetime import datetime, timedelta, timezone
        limite = (datetime.now(timezone.utc) - timedelta(seconds=60)).isoformat(timespec="seconds")
        with connect() as c:
            c.execute("UPDATE sessions SET last_seen = ? WHERE token_hash = ? AND (last_seen IS NULL OR last_seen < ?)",
                      (now_iso(), _sha(token), limite))
    except Exception:
        pass  # le suivi d'activité ne doit jamais bloquer une requête
    user = dict(row)
    user["memory_enabled"] = bool(user["memory_enabled"])
    user["pro_verified"] = bool(user["pro_verified"])
    return user


def check_credentials(email: str, password: str):
    """Renvoie la ligne utilisateur si les identifiants sont corrects, sinon None."""
    with connect() as c:
        row = c.execute("SELECT id, password_hash FROM users WHERE email = ?", (email,)).fetchone()
    stored = row["password_hash"] if row else _DUMMY_HASH
    ok = verify_password(password, stored)
    return row["id"] if (row and ok) else None


# ---------- limitation de débit (en mémoire : suffisant pour un projet académique) ----------
_FAILS: dict = {}
_HITS: dict = {}
MAX_FAILS = 5
LOCK_SECONDS = 300


def throttle_check(key: str) -> None:
    entry = _FAILS.get(key)
    if entry and entry["until"] > time.time():
        wait = int(entry["until"] - time.time()) + 1
        raise HTTPException(status_code=429, detail=f"Trop de tentatives. Réessaie dans {wait} secondes.")


def throttle_fail(key: str) -> None:
    entry = _FAILS.setdefault(key, {"count": 0, "until": 0})
    if entry["until"] and entry["until"] <= time.time():
        entry.update(count=0, until=0)
    entry["count"] += 1
    if entry["count"] >= MAX_FAILS:
        entry["until"] = time.time() + LOCK_SECONDS


def throttle_reset(key: str) -> None:
    _FAILS.pop(key, None)


def rate_limit(key: str, limit: int, window: int) -> None:
    """Au plus `limit` appels par fenêtre de `window` secondes."""
    now = time.time()
    hits = [t for t in _HITS.get(key, []) if now - t < window]
    if len(hits) >= limit:
        raise HTTPException(status_code=429, detail="Trop de demandes. Patiente quelques instants.")
    hits.append(now)
    _HITS[key] = hits
