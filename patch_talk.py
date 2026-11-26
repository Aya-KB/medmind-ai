import shutil
from pathlib import Path

def edit(path, fn):
    p = Path(path)
    t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
    n = fn(t)
    if n == t:
        print("rien change :", path); return
    shutil.copy(p, str(p) + ".bak26")
    p.write_text(n, encoding="utf-8", newline="\n")
    print("applique :", path)

HELPER = r'''

# Conversation courante : identité, « ça va ? », accusés de réception
_ACK = {"okey", "okay", "ok", "accord", "daccord", "d", "compris", "entendu", "oui", "nickel", "top", "bien", "noted", "dac", "dacc", "ouais"}
_IDENT = _re.compile(r"\bqui es[- ]?tu\b|\btu es qui\b|\bt es qui\b|\bqui etes[- ]?vous\b|\bt qui\b|who are you|what are you|presente[- ]?toi|c est quoi medmind|qu est ce que medmind|\bton nom\b|tu t appelles|comment tu t appelles|ما اسمك|من انت")
_CAPS = _re.compile(r"(que|qu) (peux|sais)[- ]?tu faire|tu peux faire quoi|tu sers a quoi|a quoi tu sers|what can you do|how can you help|comment (peux|tu peux)[- ]?tu m aider|ماذا تستطيع")
_HOWARE = _re.compile(r"\bca va\b|comment (vas|allez|va)\b|how are you|how r u|tu vas bien|\bla forme\b|labas|كيف حالك|كيداير|لاباس")
_ANS = {
    "fr": {"ident": "Je suis MedMind IA, un assistant d'information santé. Je peux t'expliquer des maladies et des symptômes, t'aider à comprendre une ordonnance ou un bilan, chercher un médicament et te conseiller sur le médecin à consulter. Je ne remplace pas un médecin et je ne pose pas de diagnostic.",
           "caps": "Je peux t'expliquer des maladies et des symptômes, t'aider à comprendre une ordonnance ou un bilan, chercher un médicament, préparer ta consultation et t'orienter vers le bon médecin. Je ne pose pas de diagnostic et je ne remplace pas un médecin.",
           "how": "Je vais bien, merci ! Et toi ? Dis-moi ce que tu ressens ou pose-moi une question de santé.",
           "ack": "Très bien ! Si tu as une autre question de santé, je suis là."},
    "en": {"ident": "I'm MedMind IA, a health information assistant. I can explain conditions and symptoms, help you understand a prescription or lab results, look up a medication and suggest which doctor to see. I don't replace a doctor and I don't diagnose.",
           "caps": "I can explain conditions and symptoms, help you understand a prescription or lab results, look up a medication, prepare your appointment and suggest which doctor to see. I don't diagnose and I don't replace a doctor.",
           "how": "I'm doing well, thank you! How about you? Tell me how you feel or ask me a health question.",
           "ack": "Great! If you have another health question, I'm here."},
    "ar": {"ident": "أنا MedMind IA، مساعد للمعلومات الصحية. أستطيع شرح الأمراض والأعراض ومساعدتك على فهم وصفة أو تحاليل والبحث عن دواء وإرشادك إلى الطبيب المناسب. لا أحل محل الطبيب ولا أضع تشخيصا.",
           "caps": "أستطيع شرح الأمراض والأعراض ومساعدتك على فهم وصفة أو تحاليل والبحث عن دواء وتحضير موعدك وإرشادك إلى الطبيب المناسب. لا أضع تشخيصا ولا أحل محل الطبيب.",
           "how": "أنا بخير، شكرا! وأنت؟ صف لي ما تشعر به أو اطرح علي سؤالا صحيا.",
           "ack": "حسنا! إذا كان لديك سؤال صحي آخر فأنا هنا."},
}


def _smalltalk_guard_v2(messages):
    last = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    if not last or len(last) > 80:
        return None
    from app.guardrails.emergency import normaliser
    norm = normaliser(last)
    words = _re.findall(r"\w+", norm)
    if not words or len(words) > 9:
        return None
    if detecter_urgence(last)["urgence"]:
        return None
    ws = set(words)
    lang = "ar" if _re.search(r"[\u0600-\u06FF]", last) else ("en" if ws & {"you", "are", "what", "who", "how", "hello", "hi", "thanks", "can"} else "fr")
    kind = None
    if _IDENT.search(norm):
        kind = "ident"
    elif _CAPS.search(norm):
        kind = "caps"
    elif _HOWARE.search(norm) and len(words) <= 7 and not (ws & {"mal", "douleur", "fievre", "pas"}):
        kind = "how"
    elif ws <= (_ACK | _FILL | {"merci"}) and ws & _ACK and "merci" not in ws:
        kind = "ack"
    if kind:
        return {"answer": _ANS[lang][kind], "emergency": False, "categories": [], "niveau": None, "specialite": None,
                "questions": [], "sources": [], "smalltalk": True}
    return _smalltalk_guard(messages)
'''

def orch(t):
    if "def _smalltalk_guard_v2" not in t:
        t = t.rstrip("\n") + "\n" + HELPER
    t = t.replace("    small = _smalltalk_guard(messages)", "    small = _smalltalk_guard_v2(messages)", 1)
    old = '    t = state["triage"]\n    niveau = t["niveau"]\n'
    new = old + ('    if _re.search(r"utilisateur|aucun probl[eè]me de sant|aucun sympt[oô]me|aucune urgence|n.exprime|ne signale|remercie", '
                 't.get("justification") or "", _re.I):\n        return n_rag(state)  # justification interne : jamais montrée\n')
    if "justification interne" not in t:
        t = t.replace(old, new, 1)
    return t
edit("app/agents/orchestrator.py", orch)
