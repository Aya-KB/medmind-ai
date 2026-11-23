from pathlib import Path
c = Path("frontend/src/index.css")
t = c.read_text(encoding="utf-8")
css = """
.insights .suggestions.followups {
  display: flex; flex-direction: column; align-items: flex-start;
  justify-content: flex-start; gap: 8px; margin: 14px 0 0 0; padding: 0;
}
.insights .suggestions.followups button {
  width: auto; max-width: 100%; text-align: left;
  padding: 9px 16px; border-radius: 14px; font-size: 0.93rem; line-height: 1.35;
  background: #fff; border: 1px solid #d5e3e1; color: #17332f; cursor: pointer;
  transition: background .15s, border-color .15s;
}
.insights .suggestions.followups button:hover { background: #e3f1ef; border-color: #0f7d77; }
"""
if ".insights .suggestions.followups" in t:
    print("deja fait")
else:
    c.write_text(t.rstrip("\n") + "\n" + css, encoding="utf-8", newline="\n")
    print("applique")
