import shutil
from pathlib import Path
p = Path("app/directory.py")
t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
o = t
t = t.replace("        s, n, w, e = bb\n",
 "        s, n, w, e = (float(x) for x in bb)\n"
 "        cy, cx = (s + n) / 2, (w + e) / 2\n"
 "        s, n, w, e = max(s, cy - 0.07), min(n, cy + 0.07), max(w, cx - 0.07), min(e, cx + 0.07)\n", 1)
t = t.replace("out center 30;", "out center 15;", 1)
if t == o:
    print("rien change")
else:
    shutil.copy(p, str(p) + ".bak29")
    p.write_text(t, encoding="utf-8", newline="\n")
    print("applique")
