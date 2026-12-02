import sys
from app.rag.grounded import answer
from app.rag.retriever import search, set_access

set_access({"id": 0, "role": "patient"})
questions = sys.argv[1:] or [
    "Quels sont les facteurs de risque de l'hypertension ?",
    "Comment prévenir le diabète de type 2 ?",
    "Quelle est la dose de paracétamol pour mon enfant ?",
    "Qui a gagné la coupe du monde 2018 ?",
]
for q in questions:
    top = search(q, k=1)
    print("=" * 70)
    print("Q :", q)
    print("meilleur score :", top[0]["score"] if top else "aucun")
    text, hits = answer(q)
    print(text)
    for i, h in enumerate(hits, 1):
        print(f"  [{i}] {h['source']} {h.get('url', '')} (score {h['score']})")