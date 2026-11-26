import sys
from app.db import connect
email = sys.argv[1].strip().lower()
with connect() as c:
    n = c.execute("UPDATE users SET role = 'admin' WHERE email = ?", (email,)).rowcount
print("admin :", email) if n else print("compte introuvable :", email)
