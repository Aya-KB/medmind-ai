import csv
import difflib
import json
import unicodedata
from pathlib import Path

from fastapi import APIRouter, Depends, Query

from app import auth

router = APIRouter(prefix="/api/drug")
FILES = [Path("data/medicaments.csv"), Path("data/medicaments_bdpm.csv")]
META_FILE = Path("data/medicaments_meta.json")

# Liste INDICATIVE de substances courantes (noms génériques).
SEED = [
    ("Paracétamol", "Antalgique et antipyrétique"), ("Ibuprofène", "Anti-inflammatoire (AINS)"),
    ("Diclofénac", "Anti-inflammatoire (AINS)"), ("Kétoprofène", "Anti-inflammatoire (AINS)"),
    ("Acide acétylsalicylique (aspirine)", "Antiagrégant plaquettaire, AINS"),
    ("Tramadol", "Antalgique opioïde"), ("Codéine", "Antalgique opioïde"),
    ("Amoxicilline", "Antibiotique (pénicilline)"), ("Amoxicilline-acide clavulanique", "Antibiotique (pénicilline)"),
    ("Azithromycine", "Antibiotique (macrolide)"), ("Ciprofloxacine", "Antibiotique (fluoroquinolone)"),
    ("Céfixime", "Antibiotique (céphalosporine)"), ("Métronidazole", "Antibiotique, antiparasitaire"),
    ("Metformine", "Antidiabétique"), ("Gliclazide", "Antidiabétique (sulfamide)"),
    ("Atorvastatine", "Hypolipémiant (statine)"), ("Simvastatine", "Hypolipémiant (statine)"),
    ("Amlodipine", "Antihypertenseur (inhibiteur calcique)"), ("Ramipril", "Antihypertenseur (IEC)"),
    ("Périndopril", "Antihypertenseur (IEC)"), ("Losartan", "Antihypertenseur (ARA II)"),
    ("Valsartan", "Antihypertenseur (ARA II)"), ("Bisoprolol", "Bêtabloquant"),
    ("Furosémide", "Diurétique"), ("Hydrochlorothiazide", "Diurétique"),
    ("Warfarine", "Anticoagulant (AVK)"), ("Clopidogrel", "Antiagrégant plaquettaire"),
    ("Oméprazole", "Antiacide (IPP)"), ("Ésoméprazole", "Antiacide (IPP)"), ("Pantoprazole", "Antiacide (IPP)"),
    ("Métoclopramide", "Antiémétique"), ("Dompéridone", "Antiémétique"), ("Lopéramide", "Antidiarrhéique"),
    ("Salbutamol", "Bronchodilatateur"), ("Cétirizine", "Antihistaminique"), ("Loratadine", "Antihistaminique"),
    ("Prednisone", "Corticoïde"), ("Prednisolone", "Corticoïde"), ("Lévothyroxine", "Hormone thyroïdienne"),
    ("Diazépam", "Benzodiazépine"), ("Alprazolam", "Benzodiazépine"),
    ("Sertraline", "Antidépresseur (ISRS)"), ("Fluoxétine", "Antidépresseur (ISRS)"),
    ("Sulfate ferreux", "Antianémique (fer)"), ("Acide folique", "Vitamine"), ("Cholécalciférol (vitamine D)", "Vitamine"),
]
_cache = {"key": None, "rows": [], "classes": [], "meta": None}


def _norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return " ".join("".join(c if c.isalnum() else " " for c in s).split())


def load():
    key = tuple((f.stat().st_mtime if f.exists() else None) for f in FILES + [META_FILE])
    if _cache["key"] == key and _cache["rows"]:
        return _cache
    cmap = {_norm(n): c for n, c in SEED}
    seen, rows = set(), []

    def add(nom, sub, cls):
        nom = " ".join((nom or "").split())[:80]
        nn = _norm(nom)
        if not nn or nn in seen:
            return
        seen.add(nn)
        sub = " ".join((sub or "").split())[:120]
        if not cls:
            first = _norm(sub.split(",")[0].split("+")[0]) if sub else nn
            for k, c in cmap.items():
                if first == k or first.startswith(k + " "):
                    cls = c
                    break
        rows.append({"nom": nom, "substance": sub, "classe": cls or "", "_n": nn, "_s": _norm(sub)})

    for n, c in SEED:
        add(n, n, c)
    for f in FILES:
        if not f.exists():
            continue
        try:
            with open(f, encoding="utf-8-sig", newline="") as fh:
                head = fh.readline()
                fh.seek(0)
                for row in csv.DictReader(fh, delimiter=";" if ";" in head else ","):
                    row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
                    add(row.get("nom"), row.get("substance"), row.get("classe", "")[:60])
        except Exception as e:
            print(f.name, ":", e)
    meta = None
    if META_FILE.exists():
        try:
            meta = json.loads(META_FILE.read_text(encoding="utf-8"))
        except Exception:
            meta = None
    _cache.update(key=key, rows=rows, classes=sorted({r["classe"] for r in rows if r["classe"]}), meta=meta)
    return _cache


def _pub(r):
    return {"nom": r["nom"], "substance": r["substance"], "classe": r["classe"]}


def resolve(name):
    """Retrouve un médicament connu à partir de ce que tape l'utilisateur (nom, substance, ou nom + dosage)."""
    k = _norm(name)
    if len(k) < 3:
        return None
    rows = load()["rows"]
    for r in rows:
        if r["_n"] == k:
            return _pub(r)
    for r in rows:
        if r["_s"] == k:
            return _pub(r)
    best = None
    for r in rows:
        if k.startswith(r["_n"] + " ") and (best is None or len(r["_n"]) > len(best["_n"])):
            best = r
    return _pub(best) if best else None


def did_you_mean(name):
    k = _norm(name)
    if len(k) < 3:
        return []
    rows = load()["rows"]
    by = {r["_n"]: r["nom"] for r in rows}
    return [by[m] for m in difflib.get_close_matches(k, list(by), n=3, cutoff=0.72)]


@router.get("/suggest")
def suggest(q: str = Query("", max_length=60), classe: str = Query("", max_length=60),
            user: dict = Depends(auth.current_user)):
    d = load()
    k = _norm(q)
    base = {"classes": d["classes"], "source": d["meta"]}
    if len(k) < 2 and not classe:
        return {"items": [], "did_you_mean": [], **base}
    out = []
    for r in d["rows"]:
        if classe and r["classe"] != classe:
            continue
        if not k:
            rank = 3
        elif r["_n"].startswith(k):
            rank = 0
        elif r["_s"].startswith(k):
            rank = 1
        elif k in r["_n"] or k in r["_s"]:
            rank = 2
        else:
            continue
        out.append((rank, len(r["_n"]), r["_n"], r))
    out.sort(key=lambda t: t[:3])
    items = [_pub(t[3]) for t in out[:12]]
    return {"items": items, "did_you_mean": did_you_mean(q) if (not items and len(k) >= 3) else [], **base}