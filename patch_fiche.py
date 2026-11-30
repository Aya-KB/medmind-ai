import shutil
from pathlib import Path
p = Path("frontend/src/App.css")
t = p.read_text(encoding="utf-8")
if "/* fiche v2 */" in t:
    print("deja fait")
else:
    css = """
/* fiche v2 */
.print-sheet { max-width: 780px; margin: 0 auto; padding: 28px 32px; background: #fff; border: 1px solid #d5e3e1;
  border-top: 8px solid #0f7d77; border-radius: 14px; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.print-sheet h2 { font-size: 1.9rem; margin: 0 0 4px; color: #0b4f4b; }
.print-sheet > p:first-of-type, .print-sheet .muted { color: #5b6f6c; }
.print-sheet h3 { font-size: 0.82rem; letter-spacing: .09em; text-transform: uppercase; color: #fff; background: #0f7d77;
  display: inline-block; padding: 4px 12px; border-radius: 999px; margin: 22px 0 10px; }
.print-sheet ul { list-style: none; padding: 0; margin: 0 0 6px; }
.print-sheet li { position: relative; padding: 7px 0 7px 30px; border-bottom: 1px dashed #d5e3e1; font-size: 1rem; line-height: 1.45; }
.print-sheet li::before { content: ""; position: absolute; left: 2px; top: 10px; width: 15px; height: 15px;
  border: 2px solid #0f7d77; border-radius: 4px; background: #fff; }
.print-sheet p { font-size: 1rem; line-height: 1.5; }
.print-sheet h3, .print-sheet li { break-inside: avoid; }
.print-sheet::after { content: "Notes pendant la consultation"; display: block; margin-top: 26px; padding-top: 10px;
  font-weight: 700; color: #0b4f4b; height: 150px;
  background: repeating-linear-gradient(transparent, transparent 33px, #b9cfcc 34px); }
@media print { .print-sheet { border-radius: 0; padding: 0; border: none; border-top: 8px solid #0f7d77; } }
"""
    shutil.copy(p, str(p) + ".bak46")
    p.write_text(t.rstrip("\n") + "\n" + css, encoding="utf-8", newline="\n")
    print("applique")
