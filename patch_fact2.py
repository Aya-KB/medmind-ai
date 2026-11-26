import shutil
from pathlib import Path
p = Path("frontend/src/Tools.jsx")
t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
o = t

# 1. sources : liens cliquables, seulement celles qui ont une URL
old_src = "{res.sources.length > 0 && ("
new_src = "{res.sources.some((s) => /^https?:\\/\\//.test(s.url || '')) && ("
t = t.replace(old_src, new_src, 1)
t = t.replace("{res.sources.map((s, i) => <span key={i} className=\"chip\">{s.source}{s.page ? ' · p.' + s.page : ''}</span>)}",
              "{res.sources.filter((s) => /^https?:\\/\\//.test(s.url || '')).map((s, i) => (\n"
              "                <a key={i} className=\"chip\" href={s.url} target=\"_blank\" rel=\"noopener noreferrer\">{s.source}</a>\n"
              "              ))}", 1)

# 2. citations des documents : masquees (vocabulaire technique pour un non-expert)
t = t.replace("{res.preuves.length > 0 && (", "{false && res.preuves.length > 0 && (", 1)

if t == o:
    print("rien change")
else:
    shutil.copy(p, str(p) + ".bak34")
    p.write_text(t, encoding="utf-8", newline="\n")
    print("applique")
