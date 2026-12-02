from app.agents.orchestrator import run
from app.rag.retriever import set_access
set_access({"id": 0, "role": "admin"})
for q in ["salut ça va ?", "comment vas-tu", "t'es qui ?", "tu peux faire quoi ?", "okey", "d'accord", "who are you", "ça va pas, j'ai mal à la poitrine"]:
    print("\nQ :", q, "\n ->", run([{"role": "user", "content": q}], "")["answer"][:150])
