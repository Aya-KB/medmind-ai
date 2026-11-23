import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path

SRC = Path("data/bdpm")
OUT = Path("data/medicaments_bdpm.csv")
META = Path("data/medicaments_meta.json")
SOURCE = "Base de données publique des médicaments (ANSM, HAS, UNCAM), Licence Ouverte"


def read(path):
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")
    return [l.split("\t") for l in text.splitlines() if l.strip()]


def main():
    f1, f2 = SRC / "CIS_bdpm.txt", SRC / "CIS_COMPO_bdpm.txt"
    missing = [f.name for f in (f1, f2) if not f.exists()]
    if missing:
        print("Fichier(s) introuvable(s) dans data\\bdpm :", ", ".join(missing))
        sys.exit(1)
    spec, compo = read(f1), read(f2)
    print(f"CIS_bdpm.txt : {len(spec)} lignes, {len(spec[0])} colonnes")
    print(f"CIS_COMPO_bdpm.txt : {len(compo)} lignes, {len(compo[0])} colonnes")

    subs = {}
    for r in compo:
        if len(r) < 4:
            continue
        if len(r) > 6 and r[6].strip().upper() not in ("SA", ""):
            continue  # on garde les substances actives, pas les fractions thérapeutiques
        name = r[3].strip()
        if name:
            lst = subs.setdefault(r[0].strip(), [])
            if name not in lst:
                lst.append(name)

    out, seen = [], set()
    for r in spec:
        if len(r) < 2:
            continue
        if len(r) > 6 and "non commercialis" in r[6].lower():
            continue
        base = re.split(r"\s+\d|,", r[1].strip(), maxsplit=1)[0].strip()
        if len(base) < 3:
            continue
        nom = base.title()
        if nom.lower() in seen:
            continue
        seen.add(nom.lower())
        out.append((nom, ", ".join(s.title() for s in subs.get(r[0].strip(), [])[:4]), ""))
    if len(out) < 500:
        print(f"ECHEC : seulement {len(out)} médicaments extraits. Les fichiers n'ont pas le format attendu : copiez-moi les deux lignes « colonnes » ci-dessus.")
        sys.exit(1)

    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["nom", "substance", "classe"])
        w.writerows(out)
    date = sys.argv[1] if len(sys.argv) > 1 else datetime.fromtimestamp(f1.stat().st_mtime).strftime("%d/%m/%Y")
    META.write_text(json.dumps({"source": SOURCE, "date": date}, ensure_ascii=False), encoding="utf-8")
    print(f"\n{len(out)} médicaments écrits dans {OUT} (date indiquée : {date})")
    print("Exemples :")
    for o in out[:6]:
        print("  ", o[0], "|", o[1])


if __name__ == "__main__":
    main()