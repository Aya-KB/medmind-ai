import time
from app.agents.orchestrator import run

CAS = [
    ("Question générale", [{"role": "user", "content": "Quels sont les signes d'un AVC ?"}]),
    ("Urgence (garde-fou)", [{"role": "user", "content": "J'ai une douleur forte dans la poitrine"}]),
    ("Infos manquantes", [{"role": "user", "content": "J'ai mal à la gorge"}]),
    ("Triage complet (2 tours)", [
        {"role": "user", "content": "J'ai mal à la gorge"},
        {"role": "assistant", "content": "Quel âge as-tu, depuis quand, et as-tu de la fièvre ?"},
        {"role": "user", "content": "Femme de 28 ans, depuis 2 jours, fièvre à 38"},
    ]),
    ("Hors sujet", [{"role": "user", "content": "Quelle est la capitale de la France ?"}]),
]

for nom, msgs in CAS:
    r = run(msgs)
    print(f"=== {nom} | urgence={r['emergency']} niveau={r['niveau']} specialite={r['specialite']} sources={len(r['sources'])}")
    print(r["answer"][:400], "\n")
    time.sleep(2)
