import shutil
from pathlib import Path

def edit(path, fn):
    p = Path(path)
    t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
    n = fn(t)
    if n == t:
        print("rien change :", path); return
    shutil.copy(p, str(p) + ".bak18")
    p.write_text(n, encoding="utf-8", newline="\n")
    print("applique :", path)

def main_py(t):
    old = "        return (set_access(user), multilingual(messages, role_profil(user), user))[1]\n"
    new = '''        result = (set_access(user), multilingual(messages, role_profil(user), user))[1]
        if (isinstance(result, dict) and not result.get("emergency") and not result.get("suggestions")
                and not result.get("questions") and (result.get("sources") or result.get("niveau"))):
            last = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
            ans = result.get("answer") or ""
            if last and len(ans) > 40:
                from app.rag.grounded import suggest_questions
                result["suggestions"] = suggest_questions(last, ans)
        return result
'''
    return t.replace(old, new, 1)
edit("app/api/main.py", main_py)

def grounded(t):
    t = t.replace("- Première phrase : réponse directe à la question.",
                  "- Première phrase : une phrase complète, avec majuscule, qui répond directement à la question et se termine elle aussi par [n].")
    t = t.replace("avec une idée par puce, sans point-virgule ni point final.",
                  "avec une idée par puce, chaque puce commençant par une majuscule, sans point-virgule ni point final.")
    t = t.replace("    except Exception:\n        return []\n    out = []",
                  "    except Exception as e:\n        print('suggestions: erreur', type(e).__name__, str(e)[:200])\n        return []\n    out = []")
    return t
edit("app/rag/grounded.py", grounded)
