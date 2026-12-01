import json
from app.rag.ingest import collection
from app.db import connect
from app import admin

def stats():
    r = collection.get(include=["documents", "metadatas"])
    n = len(r["documents"])
    bad = sum(1 for d in r["documents"] if d and d.strip()[-1:].isalpha())
    return n, bad

n0, b0 = stats()
print("avant :", n0, "extraits |", b0, "finissent par une lettre (probablement coupes)")

# 1. PDF locaux : supprime les extraits sans article_id puis reindexe
r = collection.get(include=["metadatas"])
old = [i for i, m in zip(r["ids"], r["metadatas"]) if not (m or {}).get("article_id")]
print("extraits PDF a remplacer :", len(old))
if old:
    for k in range(0, len(old), 500):
        collection.delete(ids=old[k:k + 500])
import app.rag.ingest as ing
ing.main()

# 2. articles
with connect() as c:
    rows = c.execute("SELECT * FROM articles").fetchall()
ok = sum(1 for a in rows if admin.index(a["id"], a["title"], a["audience"], json.loads(a["body"])))
print("articles reindexes :", ok, "/", len(rows))

n1, b1 = stats()
print("apres :", n1, "extraits |", b1, "finissent par une lettre")
