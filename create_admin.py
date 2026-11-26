import sys
from app import auth
from app.db import connect, init_db, now_iso

email, password = sys.argv[1].strip().lower(), sys.argv[2]
if len(password) < 8:
    sys.exit("Le mot de passe doit contenir au moins 8 caracteres.")
init_db()
h = auth.hash_password(password)
with connect() as c:
    row = c.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if row:
        c.execute("UPDATE users SET password_hash = ?, role = 'admin' WHERE email = ?", (h, email))
        print("compte existant mis a jour (admin) :", email)
    else:
        ts = now_iso()
        c.execute("INSERT INTO users (email, name, password_hash, consent_at, created_at, role) VALUES (?, ?, ?, ?, ?, 'admin')",
                  (email, "Admin", h, ts, ts))
        print("compte admin cree :", email)
