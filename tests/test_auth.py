"""Tests de l'authentification, de la base de données et de la mémoire.
Ils utilisent une base temporaire et un faux orchestrateur : aucun appel à Groq."""
import os
import sqlite3
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["MEDMIND_DB"] = os.path.join(_tmp, "test.db")

from fastapi.testclient import TestClient  # noqa: E402

import app.api.main as main  # noqa: E402
from app import auth, memory  # noqa: E402

ok = ko = 0


def check(nom, condition):
    global ok, ko
    if condition:
        ok += 1
    else:
        ko += 1
    print(f"{'OK   ' if condition else 'ECHEC'} | {nom}")


# --- faux composants (pas d'appel au LLM) ---
APPELS = []


def faux_run(messages, profil=""):
    APPELS.append({"messages": messages, "profil": profil})
    return {"answer": "Réponse de test", "emergency": False, "categories": [], "niveau": 3,
            "specialite": "ORL", "questions": [], "sources": []}


def faux_extraction(user_id, message):
    with main.connect() as c:
        c.execute("INSERT INTO memories (user_id, content, created_at) VALUES (?, ?, ?)",
                  (user_id, "Diabétique de type 2", main.now_iso()))


def faux_analyser(data):
    return {"ok": True, "valeurs": [{"nom": "Glycémie", "valeur": 1.4, "unite": "g/L", "ref_min": 0.7,
            "ref_max": 1.1, "statut": "élevé", "norme": "0.7 - 1.1"}], "nb_anormales": 1, "rejetees": [],
            "explication": "Explication de test", "avertissement": "Avertissement de test"}


main.multilingual = lambda messages, profil="", user=None: faux_run(messages, profil)
memory.extraire_et_stocker = faux_extraction
main.analyser = faux_analyser

with TestClient(main.app) as a, TestClient(main.app) as b:
    check("santé de l'API", a.get("/api/health").json() == {"status": "ok"})

    # --- accès sans connexion ---
    check("chat sans connexion refusé (401)", a.post("/api/chat", json={"message": "bonjour"}).status_code == 401)
    check("conversations sans connexion refusées (401)", a.get("/api/conversations").status_code == 401)
    check("mémoire sans connexion refusée (401)", a.get("/api/memories").status_code == 401)

    # --- inscription : validations ---
    base = {"email": "alice@example.com", "password": "motdepasse1", "name": "Alice", "consent": True}
    check("e-mail invalide refusé", a.post("/api/auth/register", json={**base, "email": "pas-un-email"}).status_code == 400)
    check("mot de passe trop court refusé", a.post("/api/auth/register", json={**base, "password": "court"}).status_code == 400)
    check("sans consentement refusé", a.post("/api/auth/register", json={**base, "consent": False}).status_code == 400)

    # --- inscription : succès ---
    r = a.post("/api/auth/register", json=base)
    check("inscription réussie", r.status_code == 200 and r.json()["user"]["email"] == "alice@example.com")
    check("cookie de session HttpOnly", "httponly" in r.headers.get("set-cookie", "").lower())
    check("/me renvoie l'utilisateur connecté", a.get("/api/auth/me").json()["user"]["name"] == "Alice")
    check("e-mail déjà utilisé refusé (409)", b.post("/api/auth/register", json=base).status_code == 409)
    check("e-mail en majuscules traité comme le même compte",
          b.post("/api/auth/register", json={**base, "email": "ALICE@example.com"}).status_code == 409)

    # --- stockage sécurisé ---
    conn = sqlite3.connect(os.environ["MEDMIND_DB"])
    pw_hash = conn.execute("SELECT password_hash FROM users").fetchone()[0]
    token = a.cookies.get(auth.COOKIE)
    tokens = [row[0] for row in conn.execute("SELECT token_hash FROM sessions")]
    consent = conn.execute("SELECT consent_at FROM users").fetchone()[0]
    conn.close()
    check("mot de passe jamais stocké en clair", "motdepasse1" not in pw_hash and pw_hash.startswith("pbkdf2_sha256$"))
    check("jeton de session jamais stocké en clair", token not in tokens and len(tokens) == 1)
    check("date de consentement enregistrée", bool(consent))

    # --- déconnexion / connexion ---
    a.post("/api/auth/logout")
    check("après déconnexion, /me refusé", a.get("/api/auth/me").status_code == 401)
    check("mauvais mot de passe refusé",
          a.post("/api/auth/login", json={"email": "alice@example.com", "password": "mauvais-mot-de-passe"}).status_code == 401)
    check("e-mail inconnu : même message d'erreur",
          a.post("/api/auth/login", json={"email": "inconnu@example.com", "password": "motdepasse1"}).json()["detail"]
          == a.post("/api/auth/login", json={"email": "alice@example.com", "password": "mauvais-mot-de-passe"}).json()["detail"])
    check("connexion réussie", a.post("/api/auth/login", json={"email": "alice@example.com", "password": "motdepasse1"}).status_code == 200)

    # --- blocage après 5 échecs ---
    codes = [b.post("/api/auth/login", json={"email": "cible@example.com", "password": "x" * 9}).status_code for _ in range(6)]
    check("blocage après 5 échecs (429)", codes[:5] == [401] * 5 and codes[5] == 429)

    # --- conversations ---
    r1 = a.post("/api/chat", json={"message": "J'ai mal à la gorge"}).json()
    cid = r1["conversation_id"]
    check("chat crée une conversation avec un titre", r1["title"] == "J'ai mal à la gorge" and cid > 0)
    r2 = a.post("/api/chat", json={"conversation_id": cid, "message": "Femme de 28 ans, depuis 2 jours"}).json()
    check("la conversation garde son identifiant", r2["conversation_id"] == cid)
    check("l'historique est relu depuis la base (3 messages au 2e tour)", len(APPELS[-1]["messages"]) == 3)
    check("l'historique contient la réponse précédente", APPELS[-1]["messages"][1]["content"] == "Réponse de test")
    conv = a.get(f"/api/conversations/{cid}").json()
    check("la conversation est relue avec 4 messages", len(conv["messages"]) == 4)
    check("les données structurées sont conservées (niveau, spécialité)",
          conv["messages"][1]["niveau"] == 3 and conv["messages"][1]["specialite"] == "ORL")
    check("message vide refusé", a.post("/api/chat", json={"message": "   "}).status_code == 400)
    check("message trop long refusé", a.post("/api/chat", json={"message": "a" * 2001}).status_code == 400)
    check("liste des conversations", len(a.get("/api/conversations").json()) == 1)

    # --- isolation entre utilisateurs ---
    b.post("/api/auth/register", json={"email": "bob@example.com", "password": "motdepasse2", "name": "Bob", "consent": True})
    check("Bob ne peut pas lire la conversation d'Alice", b.get(f"/api/conversations/{cid}").status_code == 404)
    check("Bob ne peut pas écrire dans la conversation d'Alice",
          b.post("/api/chat", json={"conversation_id": cid, "message": "test"}).status_code == 404)
    check("Bob ne peut pas supprimer la conversation d'Alice", b.delete(f"/api/conversations/{cid}").status_code == 404)
    check("Bob ne voit aucune conversation", b.get("/api/conversations").json() == [])

    # --- mémoire ---
    items = a.get("/api/memories").json()["items"]
    check("la mémoire a été alimentée en tâche de fond", len(items) >= 1 and items[0]["content"] == "Diabétique de type 2")
    a.post("/api/chat", json={"conversation_id": cid, "message": "et maintenant ?"})
    check("la mémoire est transmise à l'orchestrateur", "Diabétique de type 2" in APPELS[-1]["profil"])
    check("la mémoire d'Alice est invisible pour Bob", b.get("/api/memories").json()["items"] == [])
    a.put("/api/memories/enabled", json={"enabled": False})
    a.post("/api/chat", json={"conversation_id": cid, "message": "encore une question"})
    check("mémoire désactivée : rien n'est transmis", "Diabétique de type 2" not in APPELS[-1]["profil"])
    a.put("/api/memories/enabled", json={"enabled": True})
    mem_id = a.get("/api/memories").json()["items"][0]["id"]
    check("Bob ne peut pas supprimer la mémoire d'Alice", (b.delete(f"/api/memories/{mem_id}"), len(a.get("/api/memories").json()["items"]))[1] >= 1)
    a.delete(f"/api/memories/{mem_id}")
    check("suppression d'un souvenir", all(i["id"] != mem_id for i in a.get("/api/memories").json()["items"]))

    # --- analyse de bilan ---
    check("fichier non PDF refusé",
          a.post("/api/analyze", files={"file": ("faux.pdf", b"ceci n'est pas un pdf", "application/pdf")}).status_code == 400)
    r = a.post("/api/analyze", files={"file": ("bilan.pdf", b"%PDF-1.4 contenu", "application/pdf")}).json()
    check("analyse enregistrée dans une nouvelle conversation", r["ok"] and r["conversation_id"] != cid)
    conv2 = a.get(f"/api/conversations/{r['conversation_id']}").json()
    check("le tableau d'analyse est relu depuis la base", conv2["messages"][1]["analysis"]["nb_anormales"] == 1)

    # --- renommer, épingler, favoris ---
    r = a.patch(f"/api/conversations/{cid}", json={"title": "  Mal de gorge   (mars)  "})
    check("renommer une conversation", r.status_code == 200 and r.json()["title"] == "Mal de gorge (mars)")
    check("titre vide refusé", a.patch(f"/api/conversations/{cid}", json={"title": "   "}).status_code == 400)
    check("titre trop long refusé", a.patch(f"/api/conversations/{cid}", json={"title": "x" * 81}).status_code == 400)
    check("requête sans modification refusée", a.patch(f"/api/conversations/{cid}", json={}).status_code == 400)
    check("Bob ne peut pas renommer la conversation d'Alice",
          b.patch(f"/api/conversations/{cid}", json={"title": "piraté"}).status_code == 404)
    check("le titre d'Alice n'a pas changé", a.get(f"/api/conversations/{cid}").json()["title"] == "Mal de gorge (mars)")

    second = a.post("/api/chat", json={"message": "Question plus récente"}).json()["conversation_id"]
    order = [x["id"] for x in a.get("/api/conversations").json()]
    check("la plus récente est en premier", order[0] == second)
    r = a.patch(f"/api/conversations/{cid}", json={"pinned": True})
    check("épingler une conversation", r.status_code == 200 and r.json()["pinned"] is True)
    check("une conversation épinglée passe en tête", a.get("/api/conversations").json()[0]["id"] == cid)
    a.patch(f"/api/conversations/{cid}", json={"pinned": False})
    check("désépingler la remet à sa place", a.get("/api/conversations").json()[0]["id"] == second)
    r = a.patch(f"/api/conversations/{second}", json={"starred": True})
    check("ajouter aux favoris", r.json()["starred"] is True and a.get(f"/api/conversations/{second}").json()["starred"])
    check("les favoris sont indépendants de l'épinglage", r.json()["pinned"] is False)
    check("Bob ne peut pas épingler la conversation d'Alice",
          b.patch(f"/api/conversations/{cid}", json={"pinned": True}).status_code == 404)

    # --- recherche ---
    a.post("/api/chat", json={"conversation_id": second, "message": "J'ai de la FIÈVRE depuis hier"})
    ids = [x["id"] for x in a.get("/api/conversations", params={"q": "mal de gorge"}).json()]
    check("recherche dans le titre", ids == [cid])
    res = a.get("/api/conversations", params={"q": "fievre"}).json()
    check("recherche dans les messages, sans accents ni majuscules", [x["id"] for x in res] == [second])
    check("un extrait du message est renvoyé", "FIÈVRE" in res[0].get("snippet", ""))
    check("recherche sans résultat", a.get("/api/conversations", params={"q": "zzzintrouvable"}).json() == [])
    check("le caractère % est cherché littéralement", a.get("/api/conversations", params={"q": "%"}).json() == [])
    check("le caractère _ est cherché littéralement", a.get("/api/conversations", params={"q": "_"}).json() == [])
    check("Bob ne trouve pas les conversations d'Alice", b.get("/api/conversations", params={"q": "fievre"}).json() == [])
    check("recherche vide = liste complète", len(a.get("/api/conversations", params={"q": "  "}).json()) == len(a.get("/api/conversations").json()) == 3)

    # --- modifier un message envoyé ---
    conv = a.get(f"/api/conversations/{second}").json()
    users = [m for m in conv["messages"] if m["role"] == "user"]
    check("les messages ont un identifiant", all("id" in m for m in conv["messages"]))
    check("chat renvoie les identifiants des messages", {"user_message_id", "assistant_message_id"} <= set(r1))
    first_id = users[0]["id"]
    r = a.post(f"/api/conversations/{second}/messages/{first_id}/edit", json={"message": "Question corrigée"})
    check("modification acceptée", r.status_code == 200 and r.json()["conversation_id"] == second)
    check("l'historique avant le message modifié est vide (c'était le premier)", len(APPELS[-1]["messages"]) == 1)
    conv = a.get(f"/api/conversations/{second}").json()
    check("les messages suivants sont remplacés (2 messages)", len(conv["messages"]) == 2)
    check("le message est bien modifié", conv["messages"][0]["content"] == "Question corrigée")
    check("le titre automatique suit le premier message", conv["title"] == "Question corrigée")
    a.post("/api/chat", json={"conversation_id": second, "message": "Deuxième question"})
    conv = a.get(f"/api/conversations/{second}").json()
    second_user = [m for m in conv["messages"] if m["role"] == "user"][1]["id"]
    a.post(f"/api/conversations/{second}/messages/{second_user}/edit", json={"message": "Deuxième question, version 2"})
    check("l'historique transmis s'arrête avant le message modifié", len(APPELS[-1]["messages"]) == 3)
    conv = a.get(f"/api/conversations/{second}").json()
    check("modification d'un message du milieu : 4 messages", len(conv["messages"]) == 4)
    assistant_id = [m for m in conv["messages"] if m["role"] == "assistant"][0]["id"]
    check("un message de l'assistant n'est pas modifiable",
          a.post(f"/api/conversations/{second}/messages/{assistant_id}/edit", json={"message": "x"}).status_code == 404)
    check("message modifié vide refusé",
          a.post(f"/api/conversations/{second}/messages/{second_user}/edit", json={"message": "  "}).status_code == 400)
    check("Bob ne peut pas modifier un message d'Alice",
          b.post(f"/api/conversations/{second}/messages/{first_id}/edit", json={"message": "piraté"}).status_code == 404)

    # --- suppression ---
    check("suppression de conversation", a.delete(f"/api/conversations/{cid}").status_code == 200)
    check("conversation supprimée introuvable", a.get(f"/api/conversations/{cid}").status_code == 404)

# --- migration d'une base créée par la version précédente ---
import app.db as dbmod  # noqa: E402

ancienne = os.path.join(_tmp, "ancienne.db")
conn = sqlite3.connect(ancienne)
conn.executescript("CREATE TABLE conversations (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, "
                   "title TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL); "
                   "INSERT INTO conversations (user_id, title, created_at, updated_at) VALUES (1, 'ancienne', 'a', 'b');")
conn.close()
sauvegarde = dbmod.DB_PATH
dbmod.DB_PATH = type(sauvegarde)(ancienne)
try:
    dbmod.init_db()
    with dbmod.connect() as c:
        cols = {row["name"] for row in c.execute("PRAGMA table_info(conversations)")}
        reste = c.execute("SELECT title, pinned, starred FROM conversations").fetchone()
finally:
    dbmod.DB_PATH = sauvegarde
check("migration : colonnes épinglé et favori ajoutées", {"pinned", "starred"} <= cols)
check("migration : les anciennes données sont conservées", reste["title"] == "ancienne" and reste["pinned"] == 0)

print(f"\n{ok} tests réussis, {ko} échecs")
