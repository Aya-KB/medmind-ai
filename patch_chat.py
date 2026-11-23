import shutil
from pathlib import Path

def edit(path, fn):
    p = Path(path)
    t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
    n = fn(t)
    if n == t:
        print("rien change (deja fait ou repere introuvable) :", path)
        return
    shutil.copy(p, str(p) + ".bak16")
    p.write_text(n, encoding="utf-8", newline="\n")
    print("applique :", path)

# ---------- Chat.jsx
def chat(t):
    t = t.replace("import CopilotTools, { COPILOT_TOOLS } from './CopilotTools'",
                  "import CopilotTools from './CopilotTools'")
    a = t.index('            <div className="tool-chips">')
    b = t.index('            <div className="suggestions">')
    t = t[:a] + t[b:]
    t = t.replace("<Insights m={m} />",
                  "<Insights m={m} onAsk={send} showSuggestions={i === messages.length - 1 && !loading} />")
    return t
edit("frontend/src/Chat.jsx", chat)

# ---------- Insights.jsx
def insights(t):
    t = t.replace("export default function Insights({ m }) {",
                  "export default function Insights({ m, onAsk = () => {}, showSuggestions = false }) {")
    t = t.replace("  const label = (n) => (m.sources || []).find((s) => s.id === n)?.source || 'source ' + n\n", "")
    # liste "Sources :" en double
    a = t.index("      {(m.sources || []).some(")
    b = t.index("      {m.polyglot && (")
    t = t[:a] + t[b:]
    # carte d'incertitude -> suggestions
    a = t.index("      {m.incertitude && (")
    b = t.index("    </div>\n  )\n}", a)
    sugg = '''      {showSuggestions && m.suggestions?.length > 0 && (
        <div className="suggestions followups">
          {m.suggestions.map((q) => (
            <button key={q} onClick={() => onAsk(q)}>{q}</button>
          ))}
        </div>
      )}
'''
    return t[:a] + sugg + t[b:]
edit("frontend/src/components/Insights.jsx", insights)

# ---------- MessageView.jsx : pastilles de sources cliquables
OLD = '''              <span key={s.id} className="chip" title={`Pertinence : ${s.score}`}>
                <Icon name="doc" size={12} /> {s.source}, p.{s.page}
              </span>'''
NEW = '''              <a key={s.id} className="chip" href={/^https?:\\/\\//.test(s.url || '') ? s.url : undefined}
                 target="_blank" rel="noopener noreferrer">
                <Icon name="doc" size={12} /> {s.source}, p.{s.page}
              </a>'''
edit("frontend/src/components/MessageView.jsx", lambda t: t.replace(OLD, NEW))
