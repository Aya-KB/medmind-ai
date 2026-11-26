import re, shutil
from pathlib import Path

def edit(path, fn):
    p = Path(path)
    t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
    n = fn(t)
    if n == t:
        print("rien change :", path); return
    shutil.copy(p, str(p) + ".bak32")
    p.write_text(n, encoding="utf-8", newline="\n")
    print("applique :", path)

edit("frontend/src/Portal.jsx",
     lambda t: re.sub(r"[ \t]*\['expert', 'Expert'\],?\n", "", t))
edit("app/features.py",
     lambda t: re.sub(r'[ \t]*"expert": "Réécris pour un médecin.*?",\n', "", t))
