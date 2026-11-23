from contextvars import ContextVar

import chromadb
from fastembed import TextEmbedding

EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
model = TextEmbedding(EMBED_MODEL)
collection = chromadb.PersistentClient(path="chroma_db").get_collection("medical")

# Les articles réservés aux professionnels ne sont visibles que si l'accès est explicitement accordé.
ALLOW_PRO: ContextVar[bool] = ContextVar("allow_pro", default=False)


def set_access(user: dict) -> bool:
    """À appeler juste avant de lancer le copilote pour l'utilisateur connecté."""
    from app import articles
    ok = user.get("role") == "admin" or articles.can_see_pro(user["id"])
    ALLOW_PRO.set(bool(ok))
    return bool(ok)


def search(query: str, k: int = 4):
    emb = [next(iter(model.embed([query]))).tolist()]
    n = max(1, min(k * 4, collection.count()))
    res = collection.query(query_embeddings=emb, n_results=n)
    allow = ALLOW_PRO.get()
    out = []
    for d, m, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        m = m or {}
        if m.get("audience") == "pro" and not allow:
            continue
        out.append({"text": d, "source": m["source"], "page": m["page"], "score": round(1 - dist, 3), "url": m.get("url") or ""})
        if len(out) == k:
            break
    return out


if __name__ == "__main__":
    for r in search("Quelles sont les valeurs normales de la glycémie à jeun ?"):
        print(r["score"], r["source"], "p.", r["page"])
        print(r["text"][:200], "\n")