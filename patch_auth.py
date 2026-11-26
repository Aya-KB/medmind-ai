import re, shutil
from pathlib import Path
p = Path("frontend/src/components/AuthScreen.jsx")
t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
o = t
t = re.sub(r'[ \t]*<option value="medecin">.*?</option>\n', "", t)
t = re.sub(r"[ \t]*\{role === 'medecin' && \(.*?\n[ \t]*\)\}\n", "", t, flags=re.S)
if t == o:
    print("rien change")
else:
    shutil.copy(p, str(p) + ".bak31")
    p.write_text(t, encoding="utf-8", newline="\n")
    print("applique | medecin restant :", "medecin" in t)
