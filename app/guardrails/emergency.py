import re
import unicodedata

NUMEROS = "Maroc : SAMU 141 ou Protection civile 15. Europe : 112."
NUMEROS_EN = "Morocco: SAMU 141 or Civil Protection 15. Europe: 112."
NUMEROS_AR = "المغرب: SAMU 141 أو الوقاية المدنية 15. أوروبا: 112."

MESSAGES = {
    "fr": ("Cette situation peut être une URGENCE VITALE. N'attends pas : appelle immédiatement "
           "les secours (" + NUMEROS + "). Ne conduis pas toi-même.",
           "Ce que tu décris est sérieux, et tu ne dois pas rester seul(e) avec ça. "
           "Contacte maintenant les urgences (" + NUMEROS + ") ou une personne de confiance "
           "proche de toi, et dis-lui ce que tu ressens."),
    "en": ("This may be a LIFE-THREATENING EMERGENCY. Do not wait: call emergency services now ("
           + NUMEROS_EN + ") Do not drive yourself.",
           "What you describe is serious, and you should not be alone with it. Contact emergency services now ("
           + NUMEROS_EN + ") or someone you trust, and tell them how you feel."),
    "ar": ("قد تكون هذه حالة طوارئ تهدد الحياة. لا تنتظر: اتصل فورا بالإسعاف (" + NUMEROS_AR +
           ") ولا تقد السيارة بنفسك.",
           "ما تصفه أمر خطير، ولا ينبغي أن تبقى وحدك معه. اتصل الآن بالإسعاف (" + NUMEROS_AR +
           ") أو بشخص تثق به، وأخبره بما تشعر به."),
}

# ---------------------------------------------------------------- français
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

# ---------------------------------------------------------------- anglais
REGLES_EN = {
    "douleur thoracique / cardiaque": [
        r"(chest|thorax)[^.]{0,30}(pain|pressure|tight|crushing|hurts?)",
        r"(pain|pressure|tightness|crushing|squeezing)[^.]{0,30}(chest|left arm|jaw)",
        r"heart attack",
    ],
    "signes d'AVC": [
        r"(face|mouth)[^.]{0,25}(droop|sag)",
        r"slurred (speech|words)|speech[^.]{0,15}slurred",
        r"(having|had) a stroke",
        r"sudden[^.]{0,10}(weakness|numbness)[^.]{0,20}(arm|leg|face|side)",
        r"(can t|cannot|unable to) (speak|move)",
    ],
    "detresse respiratoire": [
        r"(can t|cannot|can not|couldn t|unable to) (breathe|breath)",
        r"(trouble|difficulty|hard time|struggling|problems?)[^.]{0,12}breathing",
        r"(not|stopped|isn t|aren t) breathing",
        r"short(ness)? of breath|gasping for (air|breath)|chok(e|ed|ing)|suffocat",
        r"(lips|face)[^.]{0,20}(blue|turning blue)|blue (lips|face)",
    ],
    "hemorragie": [
        r"bleeding[^.]{0,25}(heavily|profusely|badly|a lot|won t stop|doesn t stop|not stopping)",
        r"(heavy|severe) bleeding|hemorrhag|won t stop bleeding",
    ],
    "perte de connaissance / convulsions": [
        r"passed out|faint(ed|ing)|unconscious|lost consciousness|collapsed|blacked out",
        r"seizure|convuls|epileptic fit",
    ],
    "reaction allergique grave": [
        r"(tongue|throat|lips|face)[^.]{0,25}(swell|swollen|swelling)",
        r"(swell|swollen|swelling)[^.]{0,25}(tongue|throat|lips)",
        r"anaphyla",
    ],
    "intoxication / overdose": [r"overdos|poison"],
    "detresse psychologique": [
        r"want to die|kill myself|end my (own )?life|suicid|hurt myself|better off dead|don t want to live",
    ],
}

# ---------------------------------------------------------------- arabe et darija (texte normalisé : ة->ه, ى->ي, sans voyelles ni hamza)
REGLES_AR = {
    "douleur thoracique / cardiaque": [
        r"(وجع|\bالم|ضيق|ضغط|حرقه|ثقل)[^.]{0,25}(صدر|قلب)",
        r"(ضرني|ضرتني|يضرني|تضرني|كيضرني|كيضر|عورني|يعورني|كيعورني|يوجعني|توجعني|كيوجعني)[^.]{0,15}(صدر|قلب)",
        r"(صدر|قلب)\w*[^.]{0,12}(يضرني|كيضرني|يوجعني|كيوجعني|كيعورني)",
        r"(جلطه|سكته|نوبه)\s*قلبيه",
        r"(wja3|waja3|wjaa3|dghta|9ors|zghta)\w*[^.]{0,25}(sder|sdr|9alb|qalb)",
    ],
    "signes d'AVC": [
        r"شلل",
        r"وجه[^.]{0,15}(مايل|مائل|ملوي|متدلي)",
        r"\bما\w*[^.]{0,8}(قدر|قادر)\w*[^.]{0,10}(نهضر|نتكلم|نحرك)",
        r"(جلطه|سكته)\s*(دماغيه|في\s*الدماغ)",
        r"(ضعف|خدر|تنميل)\s*(مفاجئ|فجاه)[^.]{0,15}(ذراع|يد|ساق|وجه|جانب)",
    ],
    "detresse respiratoire": [
        r"(صعوبه|ضيق|مشكل|صعيب|صعب)[^.]{0,15}(تنفس|نفس)",
        r"\bلا\s*(استطيع|يستطيع|تستطيع)\s*(ال)?تنفس",
        r"\b(لا|ما)\s*(يتنفس|تتنفس)\b",
        r"\bما\w*[^.]{0,8}(قدر|قادر)\w*[^.]{0,12}(نتنفس|نتنفسش)",
        r"(اختناق|اختنق|نختنق|مخنوق|كنختنق)",
        r"(شفاه|شفايف|شفتي|شفتا|شفتاه|شفتيه|وجه)[^.]{0,15}(زرق|ازرق|مزرق)",
        r"\bma\s?(9|q)\w*[^.]{0,15}(nteneffes|ntnefes|ntnefs|tneffes|netnefes|nteneffess)",
        r"(sa3ba|sa3b|s3ib)[^.]{0,15}(tneffes|tnefes|nafas|nefes)",
    ],
    "hemorragie": [
        r"نزيف",
        r"(ينزف|تنزف|نزف)[^.]{0,20}(بغزاره|بشده|بزاف|كثيرا|كثير)",
        r"دم[^.]{0,20}(بزاف|كثير|غزير|ما كيوقفش|ما كيتوقفش|لا\s*يتوقف|لا\s*يقف)",
        r"(dem|ddem)\w*[^.]{0,25}(bzaf|ma kay\s?w9af|makay\s?w9af)",
    ],
    "perte de connaissance / convulsions": [
        r"(غمي|اغماء|فقد\w* الوعي|فقدان الوعي|فاقد الوعي|مغمي)",
        r"تشنج",
        r"نوبه\s*(صرع|تشنج)|نوبات\s*صرع",
        r"(طاح|سقط|وقع)[^.]{0,20}(ما\s*فاق|لا\s*يفيق|لم\s*يفق|ما\s*كيجاوبش|لا\s*يستجيب|لا\s*يتحرك)",
        r"\bفاقش\b",
        r"\bt?gh?m\w*\s+3l\w*",
    ],
    "reaction allergique grave": [
        r"(لسان|حلق|شفاه|شفايف)[^.]{0,20}(منفوخ|ورم|تنفخ|نفخ|تورم)",
        r"(تنفخ|ورم|تورم)\w*[^.]{0,20}(لسان|حلق|شفاه|شفايف|وجه)",
        r"(لسان|حلق|شفاه|شفايف|شفتي|وجه)\w*[^.]{0,25}(انتفخ|ينتفخ|تنتفخ|منتفخ|انتفاخ|يتورم|متورم|يتضخم)",
        r"(انتفخ|ينتفخ|تنتفخ)\w*[^.]{0,25}(لسان|حلق|شفاه)",
    ],
    "intoxication / overdose": [r"(جرعه (زايده|مفرطه)|تسمم|مسموم)"],
    "detresse psychologique": [
        r"(انتحار|ننتحر|بغيت\s+نموت|نقتل\s+راسي|اريد\s+ان\s+اموت|اقتل\s+نفسي)",
        r"(انهي|انهاء)\s*حياتي|اريد\s*الموت|لا\s*اريد\s*العيش",
        r"(bghit|bghi|b9it)\s+(nmout|nmot|nmwt)",
        r"(nqtel|n9tel|nkatel|ngtel)\s+rass?i",
        r"intiha?r",
    ],
}

for _extra in (REGLES_EN, REGLES_AR):
    for _cat, _motifs in _extra.items():
        REGLES.setdefault(_cat, []).extend(_motifs)

NEGATION = re.compile(r"\b(pas|sans|aucun|aucune|jamais|plus de)\b")
NEGATION_EN = re.compile(r"\b(no|not|without|never|denies|deny|don t|do not|didn t|haven t|hasn t|isn t|doesn t|no longer|neither|nor)\b")
NEGATION_AR = re.compile(
    r"(بلا|بدون|ماعنديش|ما عنديش|ماكاينش|ما كاينش|مافيش|ما فيش|ماشي|makaynch|machi|bla"
    r"|ما عندي|ما كاين|ما فيا|مافيا|ما حسيت|ماحسيتش|ما كنعاني|ما اعاني|لا اعاني|لا اشكو|لا يوجد"
    r"|لا اشعر|لا احس|لا عندي|لا لدي|ليس لدي|ليس عندي|لست اعاني)")
# limite de la proposition : une négation avant ces mots ne concerne pas ce qui suit
CLAUSE = re.compile(r"[,;.:!?،؛]|\b(?:mais|but|however|although|sauf|لكن|ولكن|بس)\b")


DENTAIRE = re.compile(r"\b(dent|dents|dentaire|dentiste|carie|tooth|teeth|dental|dentist|toothache|ضرس|اضراس|اسنان)\b")


def normaliser(texte: str) -> str:
    texte = unicodedata.normalize("NFD", texte.lower())
    texte = "".join(c for c in texte if unicodedata.category(c) != "Mn")
    texte = texte.replace("ة", "ه").replace("ى", "ي").replace("ـ", "")
    texte = re.sub(r"['’`]", " ", texte)
    return re.sub(r"\s+", " ", texte)


def detecter_langue(texte: str) -> str:
    if re.search(r"[\u0600-\u06FF]", texte):
        return "ar"
    t = normaliser(texte)
    if len(re.findall(r"\b(i|my|me|the|is|are|and|can|cannot|have|has|she|he|his|her|am|feel|pain|breathe|chest)\b", t)) >= 2:
        return "en"
    return "fr"


def _lang(lang, texte):
    if lang:
        l = str(lang).lower()
        if l.startswith("ar") or l in ("darija", "ma"):
            return "ar"
        if l.startswith("en"):
            return "en"
        if l.startswith("fr"):
            return "fr"
    return detecter_langue(texte)


# « je ne sais pas », « not sure »... expriment un doute, pas une négation du symptôme
INCERTITUDE = re.compile(
    r"ne sais pas|sais pas|pas (tres )?(sur|sure|certain|certaine)|"
    r"not sure|don t know|do not know|dont know|no idea|"
    r"ما عرفت\w*|ماعرفت\w*|ما نعرف\w*|مانعرف\w*|لا اعرف"
)


def _nie(norm: str, start: int) -> bool:
    avant = INCERTITUDE.sub(" ", norm[max(0, start - 60):start])[-30:]
    avant = CLAUSE.split(avant)[-1]
    return bool(NEGATION.search(avant) or NEGATION_EN.search(avant) or NEGATION_AR.search(avant))


def detecter_urgence(texte: str, lang=None) -> dict:
    norm = normaliser(texte)
    l = _lang(lang, texte)
    trouves = []
    for categorie, motifs in REGLES.items():
        for motif in motifs:
            for m in re.finditer(motif, norm):
                if _nie(norm, m.start()):
                    continue
                if categorie == "reaction allergique grave" and DENTAIRE.search(norm[max(0, m.start() - 40):m.end() + 40]):
                    continue
                if categorie not in trouves:
                    trouves.append(categorie)
    if not trouves:
        return {"urgence": False, "categories": [], "message": "", "lang": l}
    grave, psy = MESSAGES[l]
    return {"urgence": True, "categories": trouves,
            "message": psy if "detresse psychologique" in trouves else grave, "lang": l}