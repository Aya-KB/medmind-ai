from app.agents.orchestrator import run
from app.rag.retriever import set_access
set_access({"id": 0, "role": "admin"})
r = run([{"role": "user", "content": "Quels sont les facteurs de risque de l'hypertension ?"}], "")
print(r["answer"]); print("\nSOURCES:", [s["source"] for s in r["sources"]]); print("SUGGESTIONS:", r.get("suggestions"))
