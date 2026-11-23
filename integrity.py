import re
from pathlib import Path

CHECKS = [
 ("pro.py", "app/pro.py", ""), ("drug.py : photo", "app/drug.py", "def scan"),
 ("drug.py : reconnaissance", "app/drug.py", "known"), ("vision.py", "app/vision.py", "def vision_json"),
 ("drugs_index.py : suggestions et fautes", "app/drugs_index.py", "did_you_mean"),
 ("main.py : docs_ai", "app/api/main.py", "docs_ai.router"), ("main.py : drugs_index", "app/api/main.py", "drugs_index.router"),
 ("main.py : polyglot", "app/api/main.py", "polyglot.router"), ("main.py : pro", "app/api/main.py", "pro.router"),
 ("main.py : tables pro", "app/api/main.py", "pro.ensure_schema"), ("admin.py : n° Ordre", "app/admin.py", "license_no"),
 ("grounded.py : secours", "app/rag/grounded.py", "answer_sourced"),
 ("CopilotTools : ordonnance", "frontend/src/CopilotTools.jsx", "Rx"), ("CopilotTools : médicament", "frontend/src/CopilotTools.jsx", "Drug"),
 ("Drug.jsx : reconnaissance", "frontend/src/Drug.jsx", "r.known"), ("Portal : bandeau médecin", "frontend/src/Portal.jsx", "ProBanner"),
 ("ProBanner.jsx", "frontend/src/components/ProBanner.jsx", ""), ("Admin.jsx : n° Ordre", "frontend/src/Admin.jsx", "license_no"),
 ("AuthScreen : consentement", "frontend/src/components/AuthScreen.jsx", "photo d'une boîte"),
 ("Tools.jsx : exports", "frontend/src/Tools.jsx", "export function Consult"),
 ("api.js : suggestions", "frontend/src/api.js", "drugSuggest"), ("api.js : ordonnance", "frontend/src/api.js", "rxRead"),
 ("api.js : admin", "frontend/src/api.js", "adminDoctors"),
]
bad = 0
for label, path, marker in CHECKS:
    try:
        t = Path(path).read_text(encoding="utf-8", errors="ignore")
        ok = (marker in t) if marker else True
    except FileNotFoundError:
        ok = False
    bad += not ok
    print(("OK     " if ok else "MANQUE ") + label)
print(f"\n{bad} élément(s) manquant(s).")