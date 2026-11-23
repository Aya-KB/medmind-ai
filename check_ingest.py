from collections import Counter

from app.rag.ingest import collection

r = collection.get(include=["documents", "metadatas"])
count, bad = Counter(), []
for d, m in zip(r["documents"], r["metadatas"]):
    count[(m.get("source"), m.get("audience"))] += 1
    if "IP:" in d or "Téléchargé" in d or "cairn.info" in d.lower():
        bad.append((m.get("source"), d[:90]))
for (s, a), n in count.most_common():
    print(f"{n:4d}  [{a}]  {s}")
print("\nextraits contenant un filigrane :", len(bad))
for b in bad[:5]:
    print(" -", b)