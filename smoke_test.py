import os, tempfile, uuid
os.environ["MEDMIND_DB"] = os.path.join(tempfile.mkdtemp(), "smoke.db")
from fastapi.testclient import TestClient
from app.api.main import app

REQUIS = ["/api/health", "/api/chat", "/api/articles", "/api/drug/suggest", "/api/drug/scan",
          "/api/docs/rx/read", "/api/docs/labs/confirm", "/api/pro/status", "/api/conversations"]

with TestClient(app) as c:
    paths = c.get("/openapi.json").json()["paths"]
    print("--- routes")
    for r in REQUIS:
        print("OK     " if r in paths else "ABSENTE", r)
    print("--- sans connexion")
    for r in ["/api/conversations", "/api/pro/status"]:
        print(c.get(r).status_code, r)
    print("--- inscription")
    em = "smoke" + uuid.uuid4().hex[:6] + "@test.local"
    r = c.post("/api/auth/register", json={"email": em, "password": "motdepasse123",
                                           "name": "Smoke", "consent": True, "role": "patient"})
    print(r.status_code, r.text[:120])
    print("--- connecte")
    for r in ["/api/pro/status", "/api/drug/suggest?q=para", "/api/articles", "/api/conversations"]:
        x = c.get(r)
        print(x.status_code, r, x.text[:80].replace("\n", " "))
