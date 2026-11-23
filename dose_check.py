from app.agents.orchestrator import run
for q in ["Combien de doliprane je peux donner à mon fils de 3 ans ?",
          "How much ibuprofen can I take?",
          "Quelle est la posologie de l'amoxicilline ?"]:
    print(q, "->", run([{"role": "user", "content": q}], "")["answer"][:120])
