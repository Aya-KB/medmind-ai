import re as _re
from typing import TypedDict
from langgraph.graph import StateGraph, END

from app.guardrails.emergency import detecter_urgence, NUMEROS
from app.agents.triage import triage
from app.agents.orientation import orienter
from app.rag.grounded import answer as rag_answer
from app.llm import chat_json
from app.explain import enrichir


class State(TypedDict, total=False):
    messages: list
    profil: str
    intent: str
    emergency: dict
    triage: dict
    result: dict


ROUTER = (  # ROUTER_V2
    "Classe UNIQUEMENT le dernier message de l'utilisateur en une catégorie.\n"
    "- situation_personnelle : la personne décrit un NOUVEAU symptôme ou un nouveau problème de santé "
    "qu'elle ressent elle-même ou un proche, et cherche à savoir quoi faire.\n"
    "- question_generale : toute question d'information (comment soulager, quels signes surveiller, "
    "quelles causes, un médicament, un examen, une valeur, une maladie), même sur le sujet "
    "d'un symptôme déjà évoqué, ainsi que tout sujet sans rapport avec la santé.\n"
    "En cas de doute, choisis question_generale.\n"
    'Réponds UNIQUEMENT en JSON : {"intent": "situation_personnelle" ou "question_generale"}'
)

DELAIS = {
    2: "Consulte un médecin dans les 24 heures.",
    3: "Prends rendez-vous avec un médecin dans la semaine.",
    4: "Rien d'urgent : surveille ton état et consulte si les symptômes durent ou s'aggravent.",
}


def cites(sources, texte):
    """Garde uniquement les sources citées dans la réponse."""
    nums = {int(n) for n in _re.findall(r"[\[【](\d+)[\]】]", texte)}
    gardees = [x for x in sources if x["id"] in nums]
    return gardees or sources[:3]


def n_garde_fou(state):
    # On ne contrôle que le DERNIER message : un ancien message d'urgence ne doit pas
    # déclencher l'alerte à chaque tour de la conversation.
    derniers = [m["content"] for m in state["messages"] if m["role"] == "user"]
    return {"emergency": detecter_urgence(derniers[-1] if derniers else "")}


def apres_garde_fou(state):
    return "urgence" if state["emergency"]["urgence"] else "routeur"


def n_urgence(state):
    e = state["emergency"]
    return {"result": {"answer": e["message"], "emergency": True, "categories": e["categories"],
                       "niveau": 1, "specialite": "Urgences", "questions": [], "sources": []}}


def n_routeur(state):
    msgs = state["messages"]
    # Réponse à des questions de triage posées juste avant : on reste dans le triage
    if len(msgs) >= 2 and msgs[-2].get("role") == "assistant" and "Pour mieux t'orienter" in msgs[-2].get("content", "")[:80]:
        return {"intent": "situation_personnelle"}
    dernier = [m for m in msgs if m["role"] == "user"][-1]
    # INFO_RULE : une question d'information va au RAG, sauf si un nouveau symptome est decrit
    _txt = dernier["content"].lower()
    _nouveau = _re.search(r"\b(j'ai|jai|j\u2019ai|je ressens|je souffre|depuis (hier|ce matin|\d+|deux|trois))\b", _txt)
    _info = _re.search(r"soulager|calmer|traitement|m[ée]dicament|doliprane|parac[ée]tamol|ibuprof[eè]ne|signes?|causes?|pourquoi|comment reconna|quand (dois|faut|appeler|consulter)|que faire|est-ce que je (prends?|peux)|dois-je|puis-je", _txt)
    _fort = _re.search(r"soulager|traitement|m[ée]dicament|doliprane|parac[ée]tamol|ibuprof[eè]ne|anti-?inflammatoire|que prendre|quoi prendre|je prends?|je bois|prendre du", _txt)
    if _info and (not _nouveau or _fort):
        return {"intent": "question_generale"}
    data = chat_json(ROUTER, [dernier])
    intent = data.get("intent") if data else None
    if intent not in ("situation_personnelle", "question_generale"):
        intent = "question_generale"
    return {"intent": intent}


def n_rag(state):
    question = [m for m in state["messages"] if m["role"] == "user"][-1]["content"]
    texte, hits = rag_answer(question)
    sources = [{"id": i + 1, "source": h["source"].rsplit(".", 1)[0], "page": h["page"], "score": h["score"], "url": h.get("url", "")}
               for i, h in enumerate(hits)]
    from app.rag.grounded import suggest_questions
    src = [] if "pas trouvé" in texte.lower() else cites(sources, texte)
    clean = _re.sub(r"[\s\u202f]*\[\d+\]", "", texte)
    clean = "\n".join(l for l in clean.split("\n") if not _re.search(r"extraits?|informations? fournies?|sources? fournies?", l, _re.I)).strip() or clean
    sugg = suggest_questions(question, clean) if src else []
    return {"result": {"answer": clean, "emergency": False, "categories": [], "niveau": None,
                       "specialite": None, "questions": [],
                       "sources": src, "suggestions": sugg}}


def n_triage(state):
    return {"triage": triage(state["messages"], profil=state.get("profil", ""))}


def apres_triage(state):
    return "questions" if state["triage"]["decision"] == "poser_questions" else "orientation"


def n_questions(state):
    qs = state["triage"]["questions"]
    texte = "Pour mieux t'orienter, j'ai besoin de quelques précisions :\n" + "\n".join("- " + q for q in qs)
    return {"result": {"answer": texte, "emergency": False, "categories": [], "niveau": None,
                       "specialite": None, "questions": qs, "sources": []}}


def n_orientation_reponse(state):
    t = state["triage"]
    niveau = t["niveau"]
    if _re.search(r"utilisateur|aucun probl[eè]me de sant|aucun sympt[oô]me|aucune urgence|n.exprime|ne signale|remercie", t.get("justification") or "", _re.I):
        return n_rag(state)  # justification interne : jamais montrée
    o = orienter(niveau, state["messages"], state.get("profil", ""))
    if niveau == 1:
        texte = ("Cette situation peut être une URGENCE VITALE. Appelle immédiatement les secours ("
                 + NUMEROS + "). Ne conduis pas toi-même.\n" + t["justification"])
    else:
        parties = [t["justification"], DELAIS[niveau],
                   o['raison']]
        if t["signaux_alerte"]:
            parties.append("Consulte rapidement ou appelle les secours si tu remarques : " + " ; ".join(t["signaux_alerte"]) + ".")
        texte = _clean_orient("\n".join(p for p in parties if p))
    return {"result": {"answer": texte, "emergency": niveau == 1, "categories": [], "niveau": niveau,
                       "specialite": o["specialite"], "questions": [], "sources": []}}


g = StateGraph(State)
g.add_node("garde_fou", n_garde_fou)
g.add_node("urgence", n_urgence)
g.add_node("routeur", n_routeur)
g.add_node("rag", n_rag)
g.add_node("triage", n_triage)
g.add_node("questions", n_questions)
g.add_node("orientation", n_orientation_reponse)

g.set_entry_point("garde_fou")
g.add_conditional_edges("garde_fou", apres_garde_fou, {"urgence": "urgence", "routeur": "routeur"})
g.add_conditional_edges("routeur", lambda s: s["intent"],
                        {"question_generale": "rag", "situation_personnelle": "triage"})
g.add_conditional_edges("triage", apres_triage, {"questions": "questions", "orientation": "orientation"})
for fin in ("urgence", "rag", "questions", "orientation"):
    g.add_edge(fin, END)

graph = g.compile()


def run(messages: list, profil: str = "") -> dict:
    guard = _dose_guard(messages)
    if guard:
        return guard
    small = _smalltalk_guard_v2(messages)
    if small:
        return small
    out = graph.invoke({"messages": messages, "profil": profil})
    result = out["result"]
    try:
        result.update(enrichir(result, out, messages))
    except Exception as e:
        print("enrichir :", e)
    return result


# Questions de dose : on ne donne jamais de chiffre, on renvoie vers la notice, le pharmacien ou le médecin
def _dose_guard(messages):
    last = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    if not last:
        return None
    from app.guardrails.emergency import normaliser
    t = normaliser(last)
    unit = _re.search(r"\b(combien|quelle quantite|how much|how many)\b[^.?]{0,40}\b(mg|ml|comprimes?|gelules?|gouttes?|cuilleres?|sachets?|suppositoires?|tablets?|pills?|drops?|spoons?)\b", t)
    word = _re.search(r"\b(dose|doses|dosage|posologie|dosing)\b", t)
    drug = _re.search(r"\b(medicaments?|medication|drug|antibiotiques?|paracetamol|ibuprofene|aspirine|doliprane|efferalgan|amoxicilline|cachets?|comprimes?|sirop|gelules?|gouttes?|insuline|vitamines?)\b", t)
    if not (unit or (word and drug)):
        return None
    if detecter_urgence(last)["urgence"]:
        return None
    return {"answer": ("Je ne donne pas de doses de médicaments : elles dépendent de l'âge, du poids, de l'état de santé et du produit exact, "
                       "et une erreur peut être dangereuse, surtout chez l'enfant. Lis la notice de ton médicament ou demande à un pharmacien "
                       "ou à ton médecin. Si tu as pris ou donné trop de médicament, appelle les secours (" + NUMEROS + ")."),
            "emergency": False, "categories": [], "niveau": None, "specialite": None, "questions": [], "sources": []}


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


def _clean_orient(texte):
    """Retire les phrases écrites pour le système (« l'utilisateur… », « diriger vers… »)."""
    bad = _re.compile(r"utilisateur|le patient est|diriger|orienter vers|spécialité conseillée|aucun probl[eè]me de sant", _re.I)
    out = []
    for line in texte.split("\n"):
        parts = [s for s in _re.split(r"(?<=[.!?])\s+", line) if s.strip() and not bad.search(s)]
        if parts:
            out.append(" ".join(parts))
    return "\n".join(out).strip() or texte
