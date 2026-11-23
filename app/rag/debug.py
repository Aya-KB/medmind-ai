import sys
from app.rag.answer import answer

q = " ".join(sys.argv[1:])
texte, hits = answer(q)
print("REPONSE :\n", texte, "\n")
for i, h in enumerate(hits):
    print(f"--- [{i+1}] {h['source']} p.{h['page']} (score {h['score']})")
    print(h["text"], "\n")
