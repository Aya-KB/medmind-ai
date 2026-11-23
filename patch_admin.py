import shutil
from pathlib import Path

p = Path("frontend/src/Admin.jsx")
t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
o = t

# 1. import
if "import Dashboard" not in t:
    t = t.replace("import { LogoMark } from './components/Logo'",
                  "import { LogoMark } from './components/Logo'\nimport Dashboard from './Dashboard'", 1)

# 2. onglet par défaut
t = t.replace("useState('articles')", "useState('dashboard')", 1)

# 3. bouton, inséré avant le bouton « Articles »
key = "className={`admin-tab ${tab === 'articles'"
if "tab === 'dashboard' ? 'active'" not in t and key in t:
    i = t.index(key)
    b = t.rfind("<button", 0, i)
    ls = t.rfind("\n", 0, b) + 1
    indent = t[ls:b]
    btn = (indent + "<button\n" + indent + "  className={`admin-tab ${tab === 'dashboard' ? 'active' : ''}`}\n"
           + indent + "  onClick={() => { setTab('dashboard'); setShowForm(false) }}\n"
           + indent + ">\n" + indent + "  Tableau de bord\n" + indent + "</button>\n")
    t = t[:ls] + btn + t[ls:]

# 4. affichage
t = t.replace(") : tab === 'articles' ? (",
              ") : tab === 'dashboard' ? (\n          <Dashboard />\n        ) : tab === 'articles' ? (", 1)

if t == o:
    print("rien change")
else:
    shutil.copy(p, str(p) + ".bak23")
    p.write_text(t, encoding="utf-8", newline="\n")
    for k in ("import Dashboard", "useState('dashboard')", "setTab('dashboard')", "<Dashboard />"):
        print("OK " if k in t else "MANQUE", k)
