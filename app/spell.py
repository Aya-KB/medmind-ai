"""Fautes de frappe et mots incomplets : corrige avec le vocabulaire de la base, jamais au hasard."""
import difflib
import re
import unicodedata
from collections import Counter

_V = None
LEX = set("""bonjour bonsoir salut hello hi coucou merci thanks thank shukran ok okay okey daccord accord bye revoir au bientot
ca va cava comment vas allez tu toi et qui es t tes quoi faire peux sais sers who are you how what can do slm salam labas""".split())


def _n(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _vocab():
    global _V
    if _V is not None:
        return _V
    cnt, disp = Counter(), {}
    try:
        from app.rag.ingest import collection
        r = collection.get(include=["documents", "metadatas"])
        texts = list(r["documents"]) + [(m or {}).get("source", "") for m in r["metadatas"]]
        for d in texts:
            for w in re.findall(r"[^\W\d_]{4,}", d or ""):
                k = _n(w)
                cnt[k] += 1
                if k not in disp or (disp[k] == k and w.lower() != k):
                    disp[k] = w.lower()
    except Exception as e:
        print("spell : vocabulaire indisponible", type(e).__name__)
    keys = {k for k, c in cnt.items() if c >= 2}
    by_first = {}
    for k in keys:
        by_first.setdefault(k[0], []).append(k)
    _V = {"cnt": cnt, "disp": disp, "keys": keys, "by_first": by_first}
    return _V


def fix_smalltalk(text):
    """« bonsoar cava » -> « bonsoir ca va », seulement si TOUT le message est de la conversation courante."""
    toks = re.findall(r"\w+", _n(text))
    if not toks or len(toks) > 8:
        return None
    out, changed = [], False
    for t in toks:
        if t in LEX:
            out.append("ca va" if t == "cava" else t)
            changed = changed or t == "cava"
            continue
        m = difflib.get_close_matches(t, LEX, n=1, cutoff=0.75) if len(t) >= 3 else []
        if not m:
            return None
        out.append("ca va" if m[0] == "cava" else m[0])
        changed = True
    return " ".join(out) if changed else None


def correct(text):
    """Renvoie (texte corrigé, [(ancien, nouveau)])."""
    if re.search(r"[\u0600-\u06FF]", text or ""):
        return text, []
    v = _vocab()
    if not v["keys"]:
        return text, []
    words = list(re.finditer(r"[^\W\d_]+", text))
    changes, out, last = [], [], 0
    for idx, m in enumerate(words):
        w = m.group(0)
        k = _n(w)
        new = None
        skip = len(k) < 5 or k in v["keys"] or (w[0].isupper() and idx > 0) or w.isupper()
        if not skip:
            pool = [c for c in v["by_first"].get(k[0], []) if abs(len(c) - len(k)) <= 2]
            close = difflib.get_close_matches(k, pool, n=1, cutoff=0.85)
            if close:
                new = v["disp"][close[0]]
            elif idx == len(words) - 1 and m.end() == len(text.rstrip(" ?!.")):
                cands = sorted(((v["cnt"][c], c) for c in v["by_first"].get(k[0], []) if c.startswith(k) and len(c) >= len(k) + 2), reverse=True)
                if cands and (len(cands) == 1 or cands[0][0] >= 3 * cands[1][0]):
                    new = v["disp"][cands[0][1]]
        if new and _n(new) != k:
            out.append(text[last:m.start()])
            out.append(new)
            last = m.end()
            changes.append((w, new))
    out.append(text[last:])
    return "".join(out), changes


def prepare(messages):
    """Corrige le dernier message de l'utilisateur. Renvoie (messages, note à afficher)."""
    if not messages or messages[-1].get("role") != "user":
        return messages, ""
    last = messages[-1]["content"]
    try:
        from app.guardrails.emergency import detecter_urgence
        if detecter_urgence(last).get("urgence"):
            return messages, ""
        small = fix_smalltalk(last)
        if small:
            return messages[:-1] + [dict(messages[-1], content=small)], ""
        fixed, ch = correct(last)
    except Exception as e:
        print("spell :", type(e).__name__, str(e)[:100])
        return messages, ""
    if not ch:
        return messages, ""
    names = ", ".join("« " + n + " »" for _, n in ch[:3])
    return messages[:-1] + [dict(messages[-1], content=fixed)], "Je suppose que tu parles de " + names + ". Si ce n'est pas le cas, reformule ta question."
