import re
import app.rag.grounded as g
from app.rag.retriever import search, set_access

set_access({"id": 0, "role": "admin"})
q = "Comment prévenir le diabète de type 2 ?"

hits = [h for h in search(q, k=g.K) if h["score"] >= g.MIN_SCORE]
print("K =", g.K, "| passages retenus :", len(hits))
for i, h in enumerate(hits, 1):
    print(f"  [{i}] {h['score']:.2f} {h['source'][:60]} | {h['text'][:80]!r}")

blocks = "\n\n".join(f"[{i+1}] ({h['source']})\n{h['text']}" for i, h in enumerate(hits))
resp = g.client.chat.completions.create(
    model=g.MODEL, temperature=0,
    messages=[{"role": "system", "content": g.SYSTEM},
              {"role": "user", "content": "EXTRAITS :\n" + blocks + "\n\nQUESTION :\n<<<\n" + q + "\n>>>"}])
raw = (resp.choices[0].message.content or "").strip()
print("\n=== REPONSE BRUTE DU MODELE ===\n", raw)

allowed = g._nums(q + " " + " ".join(h["text"] for h in hits))
print("\n=== VERDICT PAR PHRASE ===")
for line in raw.split("\n"):
    for s in re.split(r"(?<=[.!?])\s+", line):
        body = re.sub(r"\[\d+\]", "", s).strip()
        if not body:
            continue
        extra = g._nums(body) - allowed
        cited = bool(re.search(r"\[\d+\]", s))
        why = "OK"
        if extra:
            why = f"REJETEE chiffres absents : {extra}"
        elif not cited and len(body) >= 50 and not re.search(r"médecin|pharmacien|consult", body, re.I):
            why = "REJETEE sans citation"
        print(f"[{why}] {s[:110]}")