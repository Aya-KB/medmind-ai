import os
import re
from dotenv import load_dotenv
from groq import Groq
from app.rag.retriever import search

load_dotenv(override=True)
client = Groq(api_key=os.environ["GROQ_API_KEY"])
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

SYSTEM = """Tu es l'assistant de connaissances médicales de MedMind AI.
Règles strictes :
- N'utilise AUCUNE connaissance extérieure : chaque phrase doit reprendre une information écrite dans la source qu'elle cite.
- N'ajoute aucun chiffre, seuil ou durée qui n'est pas écrit dans les sources.
- Cite chaque affirmation avec son numéro de source, par exemple [1].
- Si les sources ne couvrent qu'une partie de la question, réponds uniquement à cette partie et précise ce qui n'est pas couvert.
- Si les sources ne contiennent pas la réponse, dis exactement : "Je n'ai pas trouvé d'information fiable à ce sujet."
- Tu ne poses pas de diagnostic. Tu recommandes de consulter un médecin.
- Réponds dans la langue de la question, en langage simple. Si c'est du français, tutoie l'utilisateur."""


def _nombres(texte: str):
    texte = re.sub(r"\[\d+\]|【\d+】", "", texte)
    return {n for n in re.findall(r"\d+(?:[.,]\d+)?", texte) if len(n) > 1}


def answer(question: str, k: int = 6):
    hits = search(question, k)
    context = "\n\n".join(
        f"[{i+1}] ({h['source']}, p.{h['page']})\n{h['text']}" for i, h in enumerate(hits)
    )
    resp = client.chat.completions.create(
        model=MODEL,
        temperature=0,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"SOURCES :\n{context}\n\nQUESTION : {question}"},
        ],
    )
    text = resp.choices[0].message.content
    manquants = _nombres(text) - _nombres(context)
    if manquants:
        text += "\n\n[ATTENTION] Valeur(s) absente(s) des sources : " + ", ".join(sorted(manquants))
    return text, hits


if __name__ == "__main__":
    text, hits = answer("Quelle est la valeur normale de la glycémie à jeun ?")
    print(text)
    print("\nSources :")
    for i, h in enumerate(hits):
        print(f"[{i+1}] {h['source']} p.{h['page']} (score {h['score']})")
