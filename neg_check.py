from app.guardrails.emergency import detecter_urgence as d

DOIT_ALERTER = [
    "je ne sais pas j ai mal a la poitrine",
    "je ne suis pas sur mais je n arrive plus a respirer",
    "i don t know i have chest pain",
    "not sure i can't breathe",
]
NE_DOIT_PAS = [
    "je n ai pas de douleur a la poitrine",
    "pas de difficulte a respirer",
    "i have no chest pain",
    "j'ai mal à la gorge",
]
for t in DOIT_ALERTER:
    print("OK " if d(t)["urgence"] else "RATE", "| doit alerter |", t)
for t in NE_DOIT_PAS:
    print("OK " if not d(t)["urgence"] else "FAUSSE ALERTE", "| ne doit pas  |", t)
