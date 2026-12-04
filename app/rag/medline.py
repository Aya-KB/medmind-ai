import re, time
import xml.etree.ElementTree as ET
import httpx
from app.llm import client, MODEL

URL = "https://wsearch.nlm.nih.gov/ws/query"
TTL = 12 * 3600
_cache = {}

PROMPT = ("Tu aides à interroger MedlinePlus, une base médicale en anglais. À partir de la question de l'utilisateur, "
          "donne 1 à 3 mots-clés en ANGLAIS : le nom de la maladie, du symptôme ou du sujet médical principal, rien d'autre. "
          "Si la question n'est pas médicale, réponds exactement : NONE. Réponds uniquement par les mots-clés.")


def _keywords(question):
    resp = client.chat.completions.create(
        model=MODEL, temperature=0,
        messages=[{"role": "system", "content": PROMPT}, {"role": "user", "content": question}])
    kw = (resp.choices[0].message.content or "").strip().strip('"').strip("'").strip(".")
    if not kw or "NONE" in kw.upper() or len(kw) > 60:
        return None
    return kw


def medline_hits(question, max_docs=2):
    kw = _keywords(question)
    if not kw:
        return []
    now = time.time()
    cached = _cache.get(kw.lower())
    if cached and now - cached[0] < TTL:
        return cached[1]
    r = httpx.get(URL, params={"db": "healthTopics", "term": kw, "retmax": 5, "tool": "medmind_ai"}, timeout=15)
    r.raise_for_status()
    root = ET.fromstring(r.text)
    words = re.findall(r"[a-z]{4,}", kw.lower())
    hits = []
    for doc in root.iter("document"):
        title, summary, alts = "", "", []
        for node in doc.findall("content"):
            name = node.get("name")
            txt = "".join(node.itertext()).strip()
            if name == "title":
                title = txt
            elif name == "altTitle":
                alts.append(txt)
            elif name == "FullSummary":
                summary = re.sub(r"\s+", " ", txt)
        hay = (title + " " + " ".join(alts)).lower()
        if not summary or (words and not any(w in hay for w in words)):
            continue
        hits.append({"source": "MedlinePlus - " + title + ".txt", "page": 1, "score": 1.0,
                     "text": summary[:1800], "url": doc.get("url", "")})
        if len(hits) >= max_docs:
            break
    _cache[kw.lower()] = (now, hits)
    return hits
