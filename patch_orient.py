import shutil
from pathlib import Path

def edit(path, fn):
    p = Path(path)
    t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
    n = fn(t)
    if n == t:
        print("rien change :", path); return
    shutil.copy(p, str(p) + ".bak21")
    p.write_text(n, encoding="utf-8", newline="\n")
    print("applique :", path)

# 1. bannière de niveau : seulement pour l'urgence vitale
edit("frontend/src/components/MessageView.jsx",
     lambda t: t.replace("const level = m.niveau ? LEVELS[m.niveau] : null",
                         "const level = m.niveau === 1 ? LEVELS[1] : null", 1))

# 2. panneau « Pourquoi cette orientation ? »
def ins(t):
    if "{m.why && (" not in t:
        return t
    a = t.index("      {m.why && (")
    b = t.index("      {showSuggestions")
    return t[:a] + t[b:]
edit("frontend/src/components/Insights.jsx", ins)

# 3. texte d'orientation plus naturel
def orch(t):
    t = t.replace("""f"Spécialité conseillée : **{o['specialite']}**. {o['raison']}\"""", "o['raison']")
    t = t.replace('"Appelle les secours si : "', '"Consulte rapidement ou appelle les secours si tu remarques : "')
    return t
edit("app/agents/orchestrator.py", orch)
