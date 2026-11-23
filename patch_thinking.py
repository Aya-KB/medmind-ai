import shutil
from pathlib import Path

# 1. composant
comp = """import { useEffect, useState } from 'react'

const STEPS = [
  'Analyse de ta question…',
  'Recherche dans les sources médicales…',
  'Vérification des informations…',
  'Rédaction de la réponse…',
]

export default function Thinking() {
  const [i, setI] = useState(0)
  useEffect(() => {
    const t = setInterval(() => setI((v) => Math.min(v + 1, STEPS.length - 1)), 2200)
    return () => clearInterval(t)
  }, [])
  return (
    <div className="thinking" role="status" aria-live="polite">
      <span className="thinking-dot" />
      <span key={i} className="thinking-text">{STEPS[i]}</span>
    </div>
  )
}
"""
Path("frontend/src/components/Thinking.jsx").write_text(comp, encoding="utf-8", newline="\n")
print("cree : Thinking.jsx")

# 2. Chat.jsx
p = Path("frontend/src/Chat.jsx")
t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
o = t
t = t.replace("import Insights from './components/Insights'",
              "import Insights from './components/Insights'\nimport Thinking from './components/Thinking'", 1)
t = t.replace('<div className="typing" aria-label="Réponse en cours"><span /><span /><span /></div>',
              '<Thinking />', 1)
if t == o:
    print("rien change : Chat.jsx")
else:
    shutil.copy(p, str(p) + ".bak20")
    p.write_text(t, encoding="utf-8", newline="\n")
    print("applique : Chat.jsx |", "Thinking />" in t, "import Thinking" in t)

# 3. style
css = """
.thinking { display: flex; align-items: center; gap: 10px; padding: 6px 0; color: #5b6f6c; font-size: 0.95rem; }
.thinking-dot { width: 9px; height: 9px; border-radius: 50%; background: #0f7d77; animation: thinkpulse 1.2s ease-in-out infinite; }
.thinking-text { animation: thinkfade 0.4s ease; background: linear-gradient(90deg, #5b6f6c 30%, #0f7d77 50%, #5b6f6c 70%); background-size: 200% 100%; -webkit-background-clip: text; background-clip: text; color: transparent; animation: thinkfade 0.4s ease, thinkshimmer 2s linear infinite; }
@keyframes thinkpulse { 0%, 100% { opacity: .35; transform: scale(.8); } 50% { opacity: 1; transform: scale(1.1); } }
@keyframes thinkfade { from { opacity: 0; transform: translateY(3px); } to { opacity: 1; transform: none; } }
@keyframes thinkshimmer { from { background-position: 200% 0; } to { background-position: -200% 0; } }
"""
c = Path("frontend/src/index.css")
txt = c.read_text(encoding="utf-8")
if ".thinking {" not in txt:
    c.write_text(txt.rstrip("\n") + "\n" + css, encoding="utf-8", newline="\n")
    print("applique : index.css")
