from app.agents.orchestrator import run
from app.rag.retriever import set_access

set_access({"id": 0, "role": "admin"})
tests = ["Qu'est-ce que l'hypertension ?", "Comment prévenir le diabète de type 2 ?",
         "Quels sont les symptômes de l'asthme ?", "Qu'est-ce que la tuberculose ?",
         "J'ai mal à la gorge depuis deux jours"]
for m in tests:
    r = run([{"role": "user", "content": m}], "")
    if r.get("emergency"):
        b = "URGENCE"
    elif r.get("sources"):
        b = f"réponse documentaire ({len(r['sources'])} sources)"
    elif r.get("questions"):
        b = "triage : questions de suivi"
    elif r.get("niveau"):
        b = f"orientation, niveau {r['niveau']}"
    else:
        b = "documentaire sans source (pas trouvé)"
    print(f"\nQ : {m}\n  branche : {b}\n  réponse : {r['answer'][:220]!r}")