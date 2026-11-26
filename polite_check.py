from app.agents.orchestrator import run
from app.rag.retriever import set_access
set_access({"id": 0, "role": "admin"})
for q in ["merci", "Bonjour", "merci beaucoup", "merci j'ai mal à la poitrine",
          "Comment préparer ma première visite chez le médecin généraliste ?"]:
    print("\nQ :", q, "\n ->", run([{"role": "user", "content": q}], "")["answer"][:260])
