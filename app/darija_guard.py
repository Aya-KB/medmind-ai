import re

GLOSSAIRE = (
    "\nGlossaire darija (translittération ou arabe) : kerch/kerchi/كرش = ventre ; rkba/ركبة = genou ; ras/rasi/راس = tête ; "
    "sder/sdri/صدر = poitrine ; 9alb/قلب = cœur ; dher/ظهر = dos ; hlq/7lq/حلق = gorge ; wdn/ودن = oreille ; "
    "snan/ضرس = dent ; 3in/عين = œil ; lwja3/وجع = douleur ; kaydorni/كيضرني = ça me fait mal ; skhoun/سخون = fièvre ; "
    "mn barh/من البارح = depuis hier ; dba/daba = maintenant ; bzaf = beaucoup. "
    "Ne remplace JAMAIS une partie du corps par une autre. Si le message est ambigu, garde le mot tel quel dans « fr »."
)

# partie du corps : (motif dans la traduction française, motifs possibles dans le message d'origine)
BODY_PARTS = {
    "genou": (r"genou", [r"rkba", r"rokba", r"rekba", "ركب", r"genou", r"knee"]),
    "ventre": (r"ventre|estomac|abdom", [r"kerch", r"kers", r"krch", r"batn", r"bten", r"btn", "كرش", "بطن", r"ventre", r"estomac", r"stomach", r"belly"]),
    "tête": (r"tête|crâne|céphal", [r"\bras", r"rass", "راس", "رأس", r"tete", r"tête", r"head"]),
    "poitrine": (r"poitrine|thorax|cœur|coeur", [r"sder", r"sdr", r"sedr", r"9alb", r"qalb", "صدر", "قلب", r"poitrine", r"coeur", r"cœur", r"chest", r"heart"]),
    "dos": (r"\bdos\b|lombaire", [r"dher", r"dhr", r"dahr", "ظهر", r"\bdos\b", r"\bback\b"]),
    "gorge": (r"gorge", [r"hlq", r"7lq", r"halq", r"7alq", "حلق", r"gorge", r"throat"]),
    "oreille": (r"oreille", [r"wdn", r"wden", r"widn", "ودن", "أذن", r"oreille", r"\bear\b"]),
    "dent": (r"\bdents?\b|dentaire", [r"snan", "ضرس", "سنان", "اسنان", r"\bdents?\b", r"tooth", r"teeth"]),
    "oeil": (r"\bœil\b|\byeux\b|\boeil\b", [r"3in", r"3ayn", "عين", r"oeil", r"œil", r"yeux", r"\beyes?\b"]),
}

UNSURE_AR = "ما فهمتش مزيان فين كيضرك. واش تقدر توضح ليا فين كاين الألم وتعاود الجملة؟"


def body_mismatch(original, fr):
    """Vrai si la traduction cite une partie du corps que le message d'origine ne mentionne pas."""
    o, f = (original or "").lower(), (fr or "").lower()
    for fr_pat, aliases in BODY_PARTS.values():
        if re.search(fr_pat, f) and not any(re.search(a, o) for a in aliases):
            return True
    return False
