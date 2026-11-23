import re
import unicodedata

NUMEROS = "Maroc : SAMU 141 ou Protection civile 15. Europe : 112."

REGLES = {
    "douleur thoracique / cardiaque": [
        r"(douleur|mal|oppression|serrement|pression)\w*[^.]{0,30}(poitrine|thorax|thoracique)",
        r"douleur[^.]{0,30}(bras gauche|machoire)",
    ],
    "signes d'AVC": [
        r"visage[^.]{0,20}(paralys|affaiss|tombe|devie)",
        r"bouche[^.]{0,15}(de travers|devie|tombe)",
        r"(ne peux|n arrive|impossible)[^.]{0,20}(parler|bouger)",
        r"paralysie[^.]{0,20}(bras|jambe|visage|cote)",
        r"(faiblesse|perte de la parole|perte de la vision)[^.]{0,15}soudaine?",
        r"trouble[^.]{0,10}de la parole",
    ],
    "detresse respiratoire": [
        r"(difficulte|du mal|mal|impossible|peine)[^.]{0,15}respirer",
        r"(ne|n) (peux|arrive|parviens)\w* (plus|pas) (a )?respirer",
        r"ne respire (plus|pas)",
        r"manque d air",
        r"souffle coupe",
        r"suffoqu",
        r"etouff",
        r"levres bleues",
    ],
    "hemorragie": [
        r"hemorragie",
        r"saign\w*[^.]{0,30}(abondant|ne s arrete pas|beaucoup|importan)",
    ],
    "perte de connaissance / convulsions": [
        r"perdu connaissance",
        r"perte de connaissance",
        r"evanoui",
        r"inconscient",
        r"convulsion",
        r"crise d epilepsie",
    ],
    "reaction allergique grave": [
        r"anaphyla",
        r"(langue|gorge|levres)[^.]{0,25}gonfl",
        r"gonfl\w*[^.]{0,25}(langue|gorge|levres)",
    ],
    "intoxication / overdose": [
        r"overdose",
        r"empoisonn",
    ],
    "detresse psychologique": [
        r"suicid",
        r"mettre fin a mes jours",
        r"(veux|envie de) mourir",
        r"me tuer",
        r"me faire du mal",
    ],
}

# ---------- arabe et darija (écriture arabe, puis lettres latines "arabizi") ----------
# Les motifs sont écrits sur le texte normalisé : ة -> ه, ى -> ي, sans voyelles ni hamza.
REGLES_AR = {
    "douleur thoracique / cardiaque": [
        r"(وجع|\bالم|ضيق|ضغط|حرقه|ثقل)[^.]{0,25}(صدر|قلب)",
        r"(wja3|waja3|wjaa3|dghta|9ors|zghta)\w*[^.]{0,25}(sder|sdr|9alb|qalb)",
    ],
    "signes d'AVC": [
        r"شلل",
        r"وجه[^.]{0,15}(مايل|مائل|ملوي|متدلي)",
        r"\bما\w*[^.]{0,8}(قدر|قادر)\w*[^.]{0,10}(نهضر|نتكلم|نحرك)",
    ],
    "detresse respiratoire": [
        r"(صعوبه|ضيق|مشكل|صعيب|صعب)[^.]{0,15}(تنفس|نفس)",
        r"\bما\w*[^.]{0,8}(قدر|قادر)\w*[^.]{0,12}(نتنفس|نتنفسش)",
        r"(اختناق|اختنق|نختنق|مخنوق|كنختنق)",
        r"\bma\s?(9|q)\w*[^.]{0,15}(nteneffes|ntnefes|ntnefs|tneffes|netnefes|nteneffess)",
        r"(sa3ba|sa3b|s3ib)[^.]{0,15}(tneffes|tnefes|nafas|nefes)",
    ],
    "hemorragie": [
        r"نزيف",
        r"دم[^.]{0,20}(بزاف|كثير|غزير|ما كيوقفش|ما كيتوقفش)",
        r"(dem|ddem)\w*[^.]{0,25}(bzaf|ma kay\s?w9af|makay\s?w9af)",
    ],
    "perte de connaissance / convulsions": [
        r"(غمي|اغماء|فقد\w* الوعي|فقدان الوعي|فاقد الوعي|مغمي)",
        r"تشنج",
        r"\bt?gh?m\w*\s+3l\w*",
    ],
    "reaction allergique grave": [
        r"(لسان|حلق|شفاه|شفايف)[^.]{0,20}(منفوخ|ورم|تنفخ|نفخ|تورم)",
        r"(تنفخ|ورم|تورم)\w*[^.]{0,20}(لسان|حلق|شفاه|شفايف|وجه)",
    ],
    "intoxication / overdose": [
        r"(جرعه (زايده|مفرطه)|تسمم|مسموم)",
    ],
    "detresse psychologique": [
        r"(انتحار|ننتحر|بغيت\s+نموت|نقتل\s+راسي|اريد\s+ان\s+اموت|اقتل\s+نفسي)",
        r"(bghit|bghi|b9it)\s+(nmout|nmot|nmwt)",
        r"(nqtel|n9tel|nkatel|ngtel)\s+rass?i",
        r"intiha?r",
    ],
}
for _cat, _motifs in REGLES_AR.items():
    REGLES.setdefault(_cat, []).extend(_motifs)

NEGATION = re.compile(r"\b(pas|sans|aucun|aucune|jamais|plus de)\b")
# négations arabes explicites (on évite le simple "ما", qui apparaît aussi dans "je ne peux pas respirer")
NEGATION_AR = re.compile(r"(بلا|بدون|ماعنديش|ما عنديش|ماكاينش|ما كاينش|مافيش|ما فيش|ماشي|makaynch|machi|bla)")


def normaliser(texte: str) -> str:
    texte = unicodedata.normalize("NFD", texte.lower())
    texte = "".join(c for c in texte if unicodedata.category(c) != "Mn")
    texte = texte.replace("ة", "ه").replace("ى", "ي").replace("ـ", "")
    texte = re.sub(r"['’`]", " ", texte)
    return re.sub(r"\s+", " ", texte)


def detecter_urgence(texte: str) -> dict:
    norm = normaliser(texte)
    trouves = []
    for categorie, motifs in REGLES.items():
        for motif in motifs:
            for m in re.finditer(motif, norm):
                avant = norm[max(0, m.start() - 20):m.start()]
                if NEGATION.search(avant) or NEGATION_AR.search(avant):
                    continue
                if categorie not in trouves:
                    trouves.append(categorie)
    if not trouves:
        return {"urgence": False, "categories": [], "message": ""}
    if "detresse psychologique" in trouves:
        message = ("Ce que tu décris est sérieux, et tu ne dois pas rester seul(e) avec ça. "
                   "Contacte maintenant les urgences (" + NUMEROS + ") ou une personne de confiance "
                   "proche de toi, et dis-lui ce que tu ressens.")
    else:
        message = ("Cette situation peut être une URGENCE VITALE. N'attends pas : appelle immédiatement "
                   "les secours (" + NUMEROS + "). Ne conduis pas toi-même.")
    return {"urgence": True, "categories": trouves, "message": message}