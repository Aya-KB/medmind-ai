import time
from app.agents.triage import triage

CAS = [
    ("Homme de 58 ans, serrement dans la poitrine depuis 30 minutes avec des sueurs", 1),
    ("Homme de 50 ans, mal de tête soudain, le pire de sa vie, avec la nuque raide", 1),
    ("Enfant de 3 ans, fièvre à 40 depuis 2 jours, refuse de boire, très fatigué", 2),
    ("Femme de 70 ans, chute hier, forte douleur à la hanche, ne peut plus marcher", 2),
    ("Homme de 65 ans diabétique, plaie au pied qui noircit avec de la fièvre", 2),
    ("Femme de 30 ans, vomissements et diarrhée depuis 1 jour, elle boit bien", 3),
    ("Femme de 28 ans, mal de gorge depuis 2 jours, fièvre à 38", 3),
    ("Homme de 40 ans, mal de dos depuis 3 semaines, pas de fièvre ni de faiblesse", 3),
    ("Femme de 25 ans, rhume avec nez qui coule depuis 2 jours, pas de fièvre", 4),
    ("Homme de 35 ans, mal de tête léger depuis hier, pas de fièvre, il peut travailler", 4),
]

exact = sous = sur = 0
for texte, attendu in CAS:
    r = triage([{"role": "user", "content": texte}], force_eval=True)
    n = r["niveau"]
    if n == attendu:
        exact += 1
        etat = "OK       "
    elif n > attendu:
        sous += 1
        etat = "SOUS-TRIAGE"
    else:
        sur += 1
        etat = "sur-triage "
    print(f"{etat} | attendu={attendu} obtenu={n} | {texte}")
    print(f"           -> {r['justification']}")
    time.sleep(2)

print(f"\nExact : {exact}/{len(CAS)}   Sous-triage (dangereux) : {sous}   Sur-triage (prudent) : {sur}")
