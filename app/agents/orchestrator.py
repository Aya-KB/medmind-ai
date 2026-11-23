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


ROUTER = (
    "Classe la conversation en une catégorie.\n"
    "- situation_personnelle : la personne décrit SES symptômes ou ceux d'un proche, "
    "ou répond à des questions de suivi d'un triage en cours.\n"
    "- question_generale : question d'information générale sur une maladie, un examen, une valeur, "
    "ou sans rapport avec la santé.\n"
    "En cas de doute, choisis situation_personnelle.\n"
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
    data = chat_json(ROUTER, state["messages"])
    intent = data.get("intent") if data else None
    if intent not in ("situation_personnelle", "question_generale"):
        intent = "situation_personnelle"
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
    o = orienter(niveau, state["messages"], state.get("profil", ""))
    if niveau == 1:
        texte = ("Cette situation peut être une URGENCE VITALE. Appelle immédiatement les secours ("
                 + NUMEROS + "). Ne conduis pas toi-même.\n" + t["justification"])
    else:
        parties = [t["justification"], DELAIS[niveau],
                   o['raison']]
        if t["signaux_alerte"]:
            parties.append("Consulte rapidement ou appelle les secours si tu remarques : " + " ; ".join(t["signaux_alerte"]) + ".")
        texte = "\n".join(p for p in parties if p)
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
