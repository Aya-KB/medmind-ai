import shutil
from pathlib import Path
p = Path("frontend/src/Portal.jsx")
lines = p.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
keep, gone = [], []
for l in lines:
    (gone if ("appraise" in l or "Lecture critique" in l) else keep).append(l)
print("lignes supprimees :")
for l in gone:
    print("  ", l.strip())
if not gone:
    print("aucune ligne trouvee : le bouton vient d'un autre fichier")
else:
    shutil.copy(p, str(p) + ".bak67")
    p.write_text("\n".join(keep), encoding="utf-8", newline="\n")
    print("applique")
