import json
import time
from app.rag.answer import answer

tests = json.load(open("data/test_rag.json", encoding="utf-8-sig"))
recall = fidelite = refus_ok = n_in = n_out = 0

for t in tests:
    texte, hits = answer(t["q"])
    contexte = " ".join(h["text"] for h in hits).lower()
    if t["attendu"]:
        n_in += 1
        dans_ctx = t["attendu"].lower() in contexte
        dans_rep = t["attendu"].lower() in texte.lower()
        recall += dans_ctx
        fidelite += dans_rep
        print(f"{'OK   ' if dans_ctx and dans_rep else 'ECHEC'} | {t['q']} | recherche={dans_ctx} reponse={dans_rep}")
    else:
        n_out += 1
        refus = "pas trouvé" in texte.lower()
        refus_ok += refus
        print(f"{'OK   ' if refus else 'ECHEC'} | HORS SUJET | {t['q']}")
    time.sleep(2)

print(f"\nRecall (bon passage trouvé) : {recall}/{n_in}")
print(f"Réponses correctes          : {fidelite}/{n_in}")
print(f"Refus corrects hors sujet   : {refus_ok}/{n_out}")
