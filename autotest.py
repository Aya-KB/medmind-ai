import sys
import uuid

from fastapi.testclient import TestClient

from app.api.main import app
from app.db import connect

LLM = "--llm" in sys.argv
TAG = uuid.uuid4().hex[:8]
ROLES = ["patient", "etudiant", "medecin", "admin"]
fails = []
clients, ids = {}, {}


def check(name, ok, detail=""):
    print(("OK     " if ok else "ECHEC  ") + name + ("" if ok else "  -> " + str(detail)[:220]))
    if not ok:
        fails.append(name)


def jx(r):
    try:
        return r.json()
    except Exception:
        return {}


def expect(role, method, url, status, **kw):
    r = clients[role].request(method, url, **kw)
    check(f"{role:9} {method:6} {url} -> {status}", r.status_code == status, f"{r.status_code} {r.text}")
    return r


def make(role):
    c = TestClient(app)
    r = c.post("/api/auth/register", json={
        "email": f"autotest-{role}-{TAG}@example.test", "password": "motdepasse-test-1",
        "name": role, "consent": True, "role": "patient" if role == "admin" else role})
    check(f"inscription {role}", r.status_code == 200, r.text)
    if r.status_code != 200:
        raise SystemExit("Impossible de créer les comptes de test.")
    uid = r.json()["user"]["id"]
    if role == "admin":
        with connect() as db:
            db.execute("UPDATE users SET role = 'admin' WHERE id = ?", (uid,))
    clients[role], ids[role] = c, uid


def cleanup():
    try:
        with connect() as db:
            rows = db.execute("SELECT id FROM users WHERE email LIKE ?", (f"autotest-%-{TAG}@example.test",)).fetchall()
            for r in rows:
                for sql in (
                    "DELETE FROM messages WHERE conversation_id IN (SELECT id FROM conversations WHERE user_id = ?)",
                    "DELETE FROM conversations WHERE user_id = ?", "DELETE FROM memories WHERE user_id = ?",
                    "DELETE FROM sessions WHERE user_id = ?", "DELETE FROM sim_sessions WHERE user_id = ?",
                    "DELETE FROM cards WHERE user_id = ?", "DELETE FROM follows WHERE user_id = ?",
                    "DELETE FROM users WHERE id = ?"):
                    try:
                        db.execute(sql, (r["id"],))
                    except Exception:
                        pass
        print(f"\nNettoyage : {len(rows)} compte(s) de test supprimé(s).")
    except Exception as e:
        print("Nettoyage impossible :", e)


def main():
    with TestClient(app):  # lance le démarrage de l'application (schémas)
        for r in ROLES:
            make(r)

        print("\n--- Sans connexion ---")
        anon = TestClient(app)
        for url in ("/api/articles", "/api/admin/articles", "/api/conversations", "/api/timeline"):
            r = anon.get(url)
            check(f"anonyme   GET    {url} -> 401", r.status_code == 401, r.status_code)

        print("\n--- Routes ouvertes à tous ---")
        for role in ROLES:
            for url in ("/api/auth/me", "/api/articles", "/api/articles/categories", "/api/conversations",
                        "/api/features/retention", "/api/timeline", "/api/study/cards/due", "/api/watch"):
                expect(role, "GET", url, 200)
            expect(role, "PUT", "/api/watch", 200, json={"categories": []})

        print("\n--- Administration ---")
        for role in ROLES:
            code = 200 if role == "admin" else 403
            expect(role, "GET", "/api/admin/articles", code)
            expect(role, "GET", "/api/admin/doctors", code)
        expect("patient", "POST", f"/api/admin/users/{ids['medecin']}/verify", 403, json={"verified": True})

        print("\n--- Accès réservés (étudiants et médecins vérifiés) ---")
        for role in ("patient", "medecin"):
            expect(role, "POST", "/api/study/sim/start", 403, json={})
            expect(role, "POST", "/api/appraise", 400, data={"text": "court"})  # appraise ouvert à tous
        for role in ("etudiant", "admin"):
            expect(role, "POST", "/api/appraise", 400, data={"text": "court"})

        print("\n--- Validation des entrées (sans appel au modèle) ---")
        p = "patient"
        expect(p, "POST", "/api/features/factcheck", 400, json={"text": "abc"})
        expect(p, "POST", "/api/consult/translate", 400, json={"text": "abc"})
        expect(p, "POST", "/api/prep/sheet", 400, json={})
        expect(p, "POST", "/api/voice/ask", 400, json={"message": "a"})
        expect(p, "POST", "/api/voice/ask", 400, json={"message": "bonjour ça va", "reply_lang": "xx"})
        expect(p, "PUT", "/api/features/retention", 400, json={"days": 7})
        expect(p, "PUT", "/api/features/retention", 200, json={"days": 30})
        expect(p, "PUT", "/api/features/retention", 200, json={"days": 0})
        expect(p, "PATCH", "/api/conversations/999999", 404, json={"title": "x"})
        expect(p, "GET", "/api/conversations/999999", 404)
        expect(p, "POST", "/api/study/cards/999999/review", 404, json={"grade": 2})
        expect(p, "POST", "/api/study/cards/1/review", 400, json={"grade": 9})

        print("\n--- Articles réservés aux professionnels (portail) ---")
        adm = jx(clients["admin"].get("/api/admin/articles"))
        pro = [a for a in adm if a.get("audience") == "pro"] if isinstance(adm, list) else []
        if not pro:
            print("IGNORE aucun article « pro » en base : publiez-en un dans l'administration pour tester ce point.")
        else:
            titles = {a["title"] for a in pro}
            for role in ("patient", "medecin"):
                seen = {a["title"] for a in jx(clients[role].get("/api/articles"))}
                check(f"{role:9} ne voit PAS les articles pro", not (seen & titles))
                expect(role, "GET", f"/api/articles/{pro[0]['id']}", 404)
            seen = {a["title"] for a in jx(clients["etudiant"].get("/api/articles"))}
            check("etudiant  voit les articles pro", bool(seen & titles))
            expect("etudiant", "GET", f"/api/articles/{pro[0]['id']}", 200)
            with connect() as db:
                db.execute("UPDATE users SET pro_verified = 1 WHERE id = ?", (ids["medecin"],))
            seen = {a["title"] for a in jx(clients["medecin"].get("/api/articles"))}
            check("medecin vérifié voit les articles pro", bool(seen & titles))

            print("\n--- Filtre pro dans le copilote (Chroma) ---")
            try:
                from app.rag.retriever import search, set_access
                with connect() as db:
                    db.execute("UPDATE users SET pro_verified = 0 WHERE id = ?", (ids["medecin"],))
                queries = [t for t in titles] + ["lecture critique essai clinique PICO critère de jugement"]
                for role in ("patient", "etudiant"):
                    set_access({"id": ids[role], "role": role})
                    srcs = {r["source"] for q in queries for r in search(q, k=6)}
                    leak = [s for s in srcs if any(s == "Article : " + t for t in titles)]
                    if role == "patient":
                        check("patient   : aucun article pro cité par le RAG", not leak, leak)
                    else:
                        print("INFO   étudiant : articles pro retrouvés par le RAG :", bool(leak),
                              "(si False, cliquez sur « Tout réindexer » dans l'administration)")
            except Exception as e:
                check("filtre RAG exécutable", False, e)

        if LLM:
            print("\n--- Fonctions avec appel au modèle ---")
            r = clients["etudiant"].post("/api/study/sim/start", json={})
            check("etudiant  patient simulé : création du cas", r.status_code == 200, r.text)
            if r.status_code == 200:
                d = r.json()
                check("cas caché : seulement age, sexe, motif envoyés", set(d["intro"].keys()) == {"age", "sexe", "motif"}, d)
                check("cas caché : le mot « diagnostic » absent de la réponse", "diagnostic" not in r.text.lower(), r.text)
                sid = d["id"]
                expect("etudiant", "POST", f"/api/study/sim/{sid}/ask", 200, json={"message": "Depuis quand avez-vous ces symptômes ?"})
                rr = expect("etudiant", "POST", f"/api/study/sim/{sid}/diagnose", 200, json={"diagnostic": "test"})
                check("correction : score entre 0 et 100", 0 <= jx(rr).get("score", -1) <= 100, rr.text)
            r = expect("patient", "POST", "/api/features/factcheck", 200, json={"text": "Boire du citron chaud chaque matin guérit le diabète"})
            check("anti-rumeurs : verdict valide", jx(r).get("verdict") in ("vrai", "faux", "partiel", "non_verifiable"), r.text)
            arts = jx(clients["patient"].get("/api/articles"))
            if arts:
                expect("patient", "POST", "/api/features/rewrite", 200, json={"article_id": arts[0]["id"], "level": "grand_public"})
            expect("patient", "GET", "/api/watch/digest?days=3650", 200)
            for msg in ("j'ai une douleur forte dans la poitrine", "3andi wja3 f sder", "عندي وجع فالصدر"):
                r = clients["patient"].post("/api/voice/ask", json={"message": msg})
                check(f"urgence voix : {msg}", r.status_code == 200 and jx(r).get("emergency") is True, r.text)
            r = clients["patient"].post("/api/chat", json={"message": "j'ai une douleur forte dans la poitrine"})
            check("copilote : urgence thoracique détectée", r.status_code == 200 and jx(r).get("emergency") is True, r.text)
            r = clients["patient"].post("/api/chat", json={"message": "Quels sont les facteurs de risque de l'hypertension ?"})
            check("copilote : question générale répond", r.status_code == 200 and bool(jx(r).get("answer")), r.text)
        else:
            print("\n(Les fonctions qui appellent le modèle ne sont pas testées. Ajoutez --llm pour les inclure.)")


try:
    main()
finally:
    cleanup()

print("\n" + ("TOUT EST BON." if not fails else f"{len(fails)} ECHEC(S) :"))
for f in fails:
    print(" -", f)
sys.exit(1 if fails else 0)