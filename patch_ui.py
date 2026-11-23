import re, shutil
from pathlib import Path

def edit(path, fn):
    p = Path(path)
    t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
    n = fn(t)
    if n == t:
        print("rien change (deja fait ou repere introuvable) :", path)
        return
    shutil.copy(p, str(p) + ".bak14")
    p.write_text(n, encoding="utf-8", newline="\n")
    print("applique :", path)

# 1. Veille : retirer l'onglet
def f1(t):
    t = re.sub(r".*'watch', 'Veille'.*\n", "", t)
    t = re.sub(r".*tab === 'watch' && <Watch />.*\n", "", t)
    t = re.sub(r"import \{ Watch \} from './Lot5'\n", "", t)
    return t
edit("frontend/src/CopilotTools.jsx", f1)

# 2. Revision : retirer le bouton
edit("frontend/src/Tools.jsx",
     lambda t: re.sub(r".*tab === 'cards' \? 'on'.*\n", "", t))
edit("frontend/src/Portal.jsx",
     lambda t: re.sub(r"[ \t]*<button className=\"linklike\" onClick=\{\(\) => onTools\('cards'\)\}>Révision</button>[ \t]*\n?", "", t))

# 3. Sources : plus de numeros dans les pastilles
edit("frontend/src/components/MessageView.jsx",
     lambda t: t.replace("[{s.id}] {s.source}", "{s.source}"))

# 4. Carte d'incertitude : n'est plus envoyee. Suggestions ajoutees
edit("app/api/main.py",
     lambda t: t.replace('"why", "incertitude", "polyglot")', '"why", "suggestions", "polyglot")'))

# 5. Reponse : numeros [n] retires du texte, suggestions generees
OLD = '''    return {"result": {"answer": texte, "emergency": False, "categories": [], "niveau": None,
                       "specialite": None, "questions": [],
                       "sources": [] if "pas trouvé" in texte.lower() else cites(sources, texte)}}'''
NEW = r'''    from app.rag.grounded import suggest_questions
    src = [] if "pas trouvé" in texte.lower() else cites(sources, texte)
    clean = _re.sub(r"[\s\u202f]*\[\d+\]", "", texte)
    sugg = suggest_questions(question, clean) if src else []
    return {"result": {"answer": clean, "emergency": False, "categories": [], "niveau": None,
                       "specialite": None, "questions": [],
                       "sources": src, "suggestions": sugg}}'''
edit("app/agents/orchestrator.py", lambda t: t.replace(OLD, NEW, 1))

# 6. Style de reponse + fonction de suggestions
RULE_OLD = "- Réponse courte (6 phrases maximum), claire, tutoiement, dans la langue de la question (français par défaut)."
RULE_NEW = ("- Commence par répondre directement à la question en une phrase, puis développe en paragraphes courts. "
            "Tu peux utiliser une courte liste (lignes commençant par « - ») quand cela clarifie. 8 phrases maximum, sans titres ni répétitions. "
            "Ton chaleureux et naturel, comme un bon médecin qui explique, tutoiement, dans la langue de la question (français par défaut).")
SUGG = r'''

SUGG_PROMPT = ("Tu aides un utilisateur d'un assistant d'information santé. À partir de sa question et de la réponse donnée, "
               "propose exactement 3 questions de suivi courtes et utiles, une par ligne, sans numérotation ni tiret, "
               "dans la langue de la question, tutoiement. Aucune question sur une dose ou un diagnostic personnel.")


def suggest_questions(question: str, answer: str):
    try:
        resp = client.chat.completions.create(
            model=MODEL, temperature=0.4,
            messages=[{"role": "system", "content": SUGG_PROMPT},
                      {"role": "user", "content": "QUESTION :\n" + question + "\n\nRÉPONSE :\n" + answer[:1500]}])
        raw = (resp.choices[0].message.content or "").strip()
    except Exception:
        return []
    out = []
    for line in raw.split("\n"):
        q = re.sub(r"^\s*(\d+[.)]|[-•*])\s*", "", line).strip()
        if q.endswith("?") and 8 <= len(q) <= 110 and not re.search(r"\b(mg|ml)\b", q, re.I):
            out.append(q)
    return out[:3]
'''
def f6(t):
    t = t.replace(RULE_OLD, RULE_NEW)
    if "def suggest_questions" not in t:
        t = t.rstrip("\n") + "\n" + SUGG
    return t
edit("app/rag/grounded.py", f6)
