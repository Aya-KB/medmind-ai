import shutil
from pathlib import Path

def edit(path, fn):
    p = Path(path)
    t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
    n = fn(t)
    if n == t:
        print("rien change :", path); return
    shutil.copy(p, str(p) + ".bak25")
    p.write_text(n, encoding="utf-8", newline="\n")
    print("applique :", path)

# ---------- grounded.py : reponse de secours sans prefixe pour les questions pratiques
def grounded(t):
    t = t.replace("de 3 à 5 phrases maximum.",
        "de 3 à 5 phrases maximum. Commence ta réponse par le mot PRATIQUE: si la question est d'ordre pratique ou organisationnel "
        "(préparer une visite, démarches, conseils de vie courante) et ne contient aucune affirmation médicale ; "
        "sinon commence par le mot MEDICAL:.", 1)
    t = t.replace('    kept = []\n    for line in raw.split("\\n"):',
        '    tag = "PRATIQUE" if raw.lstrip().upper().startswith("PRATIQUE") else "MEDICAL"\n'
        '    raw = re.sub(r"^\\s*(PRATIQUE|MEDICAL)\\s*:?\\s*", "", raw, flags=re.I).strip()\n'
        '    kept = []\n    for line in raw.split("\\n"):', 1)
    t = t.replace("    return (PREFIX + text, []) if len(text) >= 40 else None",
        '    pre = "" if tag == "PRATIQUE" else PREFIX_SOFT\n'
        "    return (pre + text, []) if len(text) >= 40 else None", 1)
    if "PREFIX_SOFT =" not in t:
        t = t.replace("BAD = re.compile(",
            'PREFIX_SOFT = ("Je n\'ai pas de source précise sur ce sujet, voici une information générale "\n'
            '               "à confirmer avec un professionnel de santé :\\n")\nBAD = re.compile(', 1)
    return t
edit("app/rag/grounded.py", grounded)

# ---------- orchestrator.py : garde-fou politesse
HELPER = r'''

# Politesse : « merci », « bonjour »... reçoivent une réponse directe, sans triage
_THANKS = {"merci", "thanks", "thank", "thx", "shukran", "choukran", "شكرا", "ok", "accord", "super", "parfait", "cool", "genial"}
_GREET = {"bonjour", "salut", "hello", "hi", "coucou", "bonsoir", "salam", "مرحبا", "السلام", "عليكم"}
_BYE = {"revoir", "bye", "bientot"}
_FILL = {"tres", "bien", "beaucoup", "bcp", "you", "so", "much", "a", "tous", "toi", "vous", "d", "au", "la", "le", "pour", "ton",
         "votre", "aide", "reponse", "de", "rien", "ca", "et", "tout", "bonne", "journee", "soiree", "monsieur", "madame"}
_SMALL = {
    "fr": {"thanks": "De rien ! N'hésite pas si tu as une autre question de santé.",
           "greet": "Bonjour ! Je suis MedMind IA. Décris-moi ce que tu ressens ou pose-moi une question de santé.",
           "bye": "À bientôt, prends soin de toi !"},
    "en": {"thanks": "You're welcome! Feel free to ask if you have another health question.",
           "greet": "Hello! I'm MedMind IA. Tell me how you feel or ask me a health question.",
           "bye": "See you soon, take care!"},
    "ar": {"thanks": "عفوا! لا تتردد في طرح أي سؤال صحي آخر.",
           "greet": "مرحبا! أنا MedMind IA. صف لي ما تشعر به أو اطرح علي سؤالا صحيا.",
           "bye": "إلى اللقاء، اعتن بنفسك!"},
}


def _smalltalk_guard(messages):
    last = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    if not last or len(last) > 60:
        return None
    from app.guardrails.emergency import normaliser
    words = _re.findall(r"\w+", normaliser(last))
    if not words or len(words) > 6:
        return None
    ws = set(words)
    if not ws <= (_THANKS | _GREET | _BYE | _FILL):
        return None
    if detecter_urgence(last)["urgence"]:
        return None
    lang = "ar" if _re.search(r"[\u0600-\u06FF]", last) else ("en" if ws & {"thanks", "thank", "thx", "hello", "hi", "bye", "you"} else "fr")
    kind = "thanks" if ws & _THANKS else ("greet" if ws & _GREET else ("bye" if ws & _BYE else None))
    if not kind:
        return None
    return {"answer": _SMALL[lang][kind], "emergency": False, "categories": [], "niveau": None, "specialite": None,
            "questions": [], "sources": [], "smalltalk": True}
'''
def orch(t):
    if "def _smalltalk_guard" not in t:
        t = t.rstrip("\n") + "\n" + HELPER
    old = "    guard = _dose_guard(messages)\n    if guard:\n        return guard\n"
    new = old + "    small = _smalltalk_guard(messages)\n    if small:\n        return small\n"
    if "small = _smalltalk_guard" not in t:
        t = t.replace(old, new, 1)
    return t
edit("app/agents/orchestrator.py", orch)

# ---------- main.py : suggestions aussi pour les reponses de secours, jamais pour la politesse
def main_py(t):
    old = '''and not result.get("questions") and (result.get("sources") or result.get("niveau"))):'''
    new = '''and not result.get("questions") and not result.get("smalltalk")
                and "sort de mon domaine" not in (result.get("answer") or "")):'''
    return t.replace(old, new, 1)
edit("app/api/main.py", main_py)
