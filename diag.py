from collections import Counter

import httpx

from app.db import connect


def title(t):
    print("\n" + "=" * 8, t)


title("1. Le modèle d'IA répond-il ? (clé Groq)")
try:
    from app.llm import MODEL, client
    r = client.chat.completions.create(model=MODEL, temperature=0, max_tokens=20,
                                       messages=[{"role": "user", "content": "Réponds par le mot OK."}])
    print("OK : le modèle répond ->", (r.choices[0].message.content or "").strip()[:40], "| modèle :", MODEL)
except Exception as e:
    print("PROBLEME : l'appel au modèle échoue ->", type(e).__name__, str(e)[:200])
    print("-> clé Groq absente, erronée ou révoquée : mettez la nouvelle dans .env (GROQ_API_KEY=...) et relancez le backend.")

title("2. Que contient la base de connaissances (Chroma) ?")
from app.rag.ingest import collection
n = collection.count()
print("extraits indexés :", n)
if n:
    meta = collection.get(include=["metadatas"])["metadatas"]
    cnt = Counter((m.get("source"), m.get("audience", "public")) for m in meta)
    print("documents distincts :", len(cnt), "| extraits avec lien :", sum(1 for m in meta if m.get("url")))
    for (s, a), k in cnt.most_common(12):
        print(f"  {k:4d} [{a}] {s}")
else:
    print("-> la base est VIDE : le copilote n'a aucune source, il répondra « pas trouvé » à tout.")

title("3. Articles du portail (SQLite)")
try:
    with connect() as db:
        tot = db.execute("SELECT COUNT(*) AS n FROM articles").fetchone()["n"]
        src = db.execute("SELECT COUNT(*) AS n FROM articles WHERE source_url != ''").fetchone()["n"]
    print(f"{tot} article(s), dont {src} importé(s) depuis une source avec lien")
except Exception as e:
    print("PROBLEME :", e)

title("4. La recherche trouve-t-elle quelque chose ? (meilleurs scores)")
from app.rag.retriever import search, set_access
set_access({"id": 0, "role": "admin"})
QS = ["Quels sont les facteurs de risque de l'hypertension ?", "Comment prévenir le diabète de type 2 ?",
      "Quels sont les symptômes de l'asthme ?", "Qu'est-ce que la tuberculose ?"]
if n:
    for q in QS:
        print("Q :", q)
        for h in search(q, k=3):
            print(f"    score {h['score']:.2f}  {h['source'][:70]}")
else:
    print("(base vide : rien à chercher)")

title("5. Réponse complète du copilote")
try:
    from app.rag.grounded import MIN_SCORE, answer
    print("seuil de pertinence RAG_MIN_SCORE :", MIN_SCORE)
    for q in QS[:2]:
        text, hits = answer(q)
        print("Q :", q, "\n  ->", text[:300].replace("\n", " "), "\n  sources :", len(hits))
except Exception as e:
    print("PROBLEME :", type(e).__name__, str(e)[:200])

title("6. Accès réseau à l'OMS (pour l'import des articles)")
try:
    r = httpx.get("https://www.who.int/fr/news-room/fact-sheets/detail/hypertension",
                  headers={"User-Agent": "Mozilla/5.0 (MedMind IA)"}, follow_redirects=True, timeout=30)
    print("statut HTTP :", r.status_code, "| taille :", len(r.text), "caractères")
except Exception as e:
    print("PROBLEME : impossible de joindre who.int ->", type(e).__name__, str(e)[:150])