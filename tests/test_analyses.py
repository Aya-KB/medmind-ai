from app.agents.analyses import analyser

data = open("data/bilan_test.pdf", "rb").read()
r = analyser(data)

if not r["ok"]:
    print("ECHEC :", r["erreur"])
else:
    print(f"{'Analyse':<28}{'Valeur':>10} {'Unité':<8}{'Norme':<14}Statut")
    print("-" * 70)
    for v in r["valeurs"]:
        print(f"{v['nom']:<28}{v['valeur']:>10g} {v['unite']:<8}{v['norme']:<14}{v['statut']}")
    print(f"\nHors normes : {r['nb_anormales']}   Valeurs rejetées (absentes du document) : {r['rejetees']}")
    print("\nEXPLICATION :\n", r["explication"])
    print("\n", r["avertissement"])