"""Agent Analyses : lit un bilan biologique (PDF avec texte), extrait les valeurs,
les compare aux normes IMPRIMEES SUR LE DOCUMENT (calcul en Python, pas par le LLM),
puis explique en langage simple les valeurs hors normes."""
import re
from io import BytesIO

from pypdf import PdfReader  # type: ignore

from app.llm import chat_json, client, MODEL

SYSTEM_EXTRACTION = """Tu es un outil d'extraction de données. On te donne le texte d'un bilan biologique.
Extrait chaque analyse chiffrée. Règles strictes :
- Recopie uniquement ce qui est ÉCRIT dans le document. N'invente aucune valeur et aucune norme.
- "valeur" est un nombre (utilise le point comme séparateur décimal).
- "ref_min" et "ref_max" sont les normes imprimées sur le document pour cette analyse. Mets null si elles ne sont pas écrites.
  Exemples : "0,70 - 1,10" donne ref_min 0.70 et ref_max 1.10 ; "< 2,00" donne ref_min null et ref_max 2.00 ; "> 40" donne ref_min 40 et ref_max null.
- Ignore les informations qui ne sont pas des analyses (nom du patient, dates, adresses, commentaires).
Réponds UNIQUEMENT avec un objet JSON :
{"analyses": [{"nom": "...", "valeur": 0.0, "unite": "...", "ref_min": null, "ref_max": null}]}"""

SYSTEM_EXPLICATION = """Tu es l'agent d'explication des analyses de MedMind AI. On te donne la liste des résultats HORS des normes du document (le calcul est déjà fait, ne le refais pas).
Pour chaque résultat :
- dis en une phrase simple ce que mesure cette analyse ;
- dis ce que signifie, de façon GÉNÉRALE, uniquement le sens du résultat indiqué (bas ou élevé). N'explique JAMAIS l'autre sens.
Règles strictes :
- Tu ne poses AUCUN diagnostic et tu ne dis jamais que la personne a telle maladie.
- Tu ne proposes aucun traitement, aucun médicament et aucune dose.
- N'invente aucune valeur et aucune norme, utilise uniquement celles fournies.
- Tutoie la personne, avec des mots simples et rassurants sans minimiser.
- Termine par une phrase recommandant d'en parler à un médecin qui connaît son dossier."""

AVERTISSEMENT = ("Cette lecture est une aide à la compréhension, pas un diagnostic. "
                 "Une valeur hors norme n'indique pas forcément un problème : seul un médecin peut l'interpréter "
                 "avec ton dossier complet.")


def lire_pdf(data: bytes) -> str:
    reader = PdfReader(BytesIO(data))
    return "\n".join((p.extract_text() or "") for p in reader.pages).strip()


def _nombres(texte: str) -> set:
    return {round(float(n.replace(",", ".")), 4) for n in re.findall(r"\d+(?:[.,]\d+)?", texte)}


def _num(x):
    try:
        return float(str(x).replace(",", "."))
    except (TypeError, ValueError):
        return None


def extraire_valeurs(texte: str):
    """Retourne (valeurs_valides, rejetees). Toute valeur absente du document est rejetée."""
    data = chat_json(SYSTEM_EXTRACTION, [{"role": "user", "content": texte[:12000]}])
    if not data or not isinstance(data.get("analyses"), list):
        return [], []
    presents = _nombres(texte)
    valides, rejetees = [], []
    for a in data["analyses"]:
        if not isinstance(a, dict) or not isinstance(a.get("nom"), str):
            continue
        valeur = _num(a.get("valeur"))
        if valeur is None or round(valeur, 4) not in presents:
            rejetees.append(a.get("nom", "?"))
            continue
        ref_min, ref_max = _num(a.get("ref_min")), _num(a.get("ref_max"))
        # une norme qui n'apparaît pas dans le document est une norme inventée : on l'ignore
        if ref_min is not None and round(ref_min, 4) not in presents:
            ref_min = None
        if ref_max is not None and round(ref_max, 4) not in presents:
            ref_max = None
        valides.append({"nom": a["nom"].strip(), "valeur": valeur, "unite": str(a.get("unite") or "").strip(),
                        "ref_min": ref_min, "ref_max": ref_max})
    return valides, rejetees


def statut(v: dict) -> str:
    if v["ref_min"] is None and v["ref_max"] is None:
        return "inconnu"
    if v["ref_min"] is not None and v["valeur"] < v["ref_min"]:
        return "bas"
    if v["ref_max"] is not None and v["valeur"] > v["ref_max"]:
        return "élevé"
    return "normal"


def _fmt(x):
    return "" if x is None else f"{x:g}"


def norme_texte(v: dict) -> str:
    if v["ref_min"] is not None and v["ref_max"] is not None:
        return f"{_fmt(v['ref_min'])} - {_fmt(v['ref_max'])}"
    if v["ref_max"] is not None:
        return f"< {_fmt(v['ref_max'])}"
    if v["ref_min"] is not None:
        return f"> {_fmt(v['ref_min'])}"
    return "non indiquée"


def expliquer(anormales: list) -> str:
    if not anormales:
        return "Toutes les valeurs dont la norme est indiquée sont dans les limites du document."
    lignes = "\n".join(f"- {v['nom']} : {_fmt(v['valeur'])} {v['unite']} (norme {norme_texte(v)}, résultat {v['statut']})"
                       for v in anormales)
    try:
        resp = client.chat.completions.create(
            model=MODEL, temperature=0,
            messages=[{"role": "system", "content": SYSTEM_EXPLICATION},
                      {"role": "user", "content": "Résultats hors normes :\n" + lignes}])
        return resp.choices[0].message.content.strip()
    except Exception:
        return "L'explication automatique est indisponible. Montre ces résultats à ton médecin."


def analyser(data: bytes) -> dict:
    try:
        texte = lire_pdf(data)
    except Exception:
        return {"ok": False, "erreur": "Ce fichier n'a pas pu être lu comme un PDF."}
    if len(texte) < 30:
        return {"ok": False, "erreur": "Ce PDF ne contient pas de texte (scan ou photo). "
                                       "La lecture des images arrive dans une prochaine étape."}
    valeurs, rejetees = extraire_valeurs(texte)
    if not valeurs:
        return {"ok": False, "erreur": "Aucune analyse chiffrée n'a pu être extraite de ce document."}
    for v in valeurs:
        v["statut"] = statut(v)
        v["norme"] = norme_texte(v)
    anormales = [v for v in valeurs if v["statut"] in ("bas", "élevé")]
    return {"ok": True, "valeurs": valeurs, "nb_anormales": len(anormales), "rejetees": rejetees,
            "explication": expliquer(anormales), "avertissement": AVERTISSEMENT}