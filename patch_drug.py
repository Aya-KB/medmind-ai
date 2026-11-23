import re, shutil
from pathlib import Path
p = Path("frontend/src/Tools.jsx")
t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
n = re.sub(r"[ \t]*<button className=\{tab === 'drug' \? 'on' : ''\} onClick=\{\(\) => setTab\('drug'\)\}>Médicament</button>[ \t]*\n", "", t)
n = n.replace(": tab === 'drug' ? <Drug /> : <Privacy />", ": <Privacy />")
if n == t:
    print("rien change (deja fait ou repere introuvable)")
else:
    shutil.copy(p, str(p) + ".bak15")
    p.write_text(n, encoding="utf-8", newline="\n")
    print("applique")
