import shutil
from pathlib import Path
p = Path("frontend/src/components/AuthScreen.jsx")
t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
bloc = '''            {register && (
              <label>
                Je suis
                <select value={role} onChange={(e) => setRole(e.target.value)}>
                  <option value="patient">Patient / grand public</option>
                  <option value="etudiant">Étudiant en médecine</option>
                </select>
              </label>
            )}

'''
if bloc not in t:
    print("ECHEC : bloc introuvable, fichier non modifie")
else:
    shutil.copy(p, str(p) + ".bak39")
    p.write_text(t.replace(bloc, "", 1), encoding="utf-8", newline="\n")
    print("applique")
