from pathlib import Path
p = Path("app/rag/grounded.py")
t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
a = t.index("SUGG_PROMPT = (")
b = t.index("def suggest_questions")
new = '''SUGG_PROMPT = ("Tu génères des suggestions de questions pour un assistant d'information santé. "
               "Propose exactement 3 questions que L'UTILISATEUR pourrait poser ensuite à l'assistant, "
               "à la première personne (ex. « Comment réduire ma consommation de sel ? »), liées à sa question et à la réponse. "
               "Une par ligne, sans numérotation ni tiret, courtes, dans la langue de la question. "
               "Jamais de question adressée à l'utilisateur, aucune question sur une dose ou un diagnostic personnel.")


'''
p.write_text(t[:a] + new + t[b:], encoding="utf-8", newline="\n")
print("applique")
