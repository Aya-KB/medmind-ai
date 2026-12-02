from app.spell import prepare
for q in ["bonsoar", "mersi beaucoup", "cava et toi", "bonjuor", "qui es tu",
          "quels sont les symptomes du diabet", "hypertention arterielle", "asthmme", "j'ai mal à la poitrine",
          "Doliprane pour le mal de tête"]:
    m, note = prepare([{"role": "user", "content": q}])
    print(repr(q), "->", repr(m[-1]["content"]), "|", note[:70])
