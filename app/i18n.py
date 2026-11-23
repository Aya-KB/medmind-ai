"""Textes fixes produits par le serveur, en français, arabe et anglais."""

LANGS = ("fr", "ar", "en")
LANG_NAMES = {"fr": "français", "ar": "arabe", "en": "anglais"}


def norm_lang(lang) -> str:
    lang = (lang or "fr").lower()[:2]
    return lang if lang in LANGS else "fr"


NUMBERS = {
    "fr": "Maroc : SAMU 141 ou Protection civile 15. Europe : 112.",
    "en": "Morocco: SAMU 141 or Civil Protection 15. Europe: 112.",
    "ar": "المغرب: الإسعاف (SAMU) 141 أو الوقاية المدنية 15. أوروبا: 112.",
}

M = {
    "no_info": {
        "fr": "Je n'ai pas trouvé d'information fiable à ce sujet.",
        "en": "I couldn't find reliable information on this topic.",
        "ar": "لم أجد معلومات موثوقة حول هذا الموضوع.",
    },
    "emergency": {
        "fr": "Cette situation peut être une URGENCE VITALE. N'attends pas : appelle immédiatement les secours ({numbers}). Ne conduis pas toi-même.",
        "en": "This may be a LIFE-THREATENING EMERGENCY. Do not wait: call emergency services immediately ({numbers}). Do not drive yourself.",
        "ar": "قد تكون هذه حالة طارئة تهدد الحياة. لا تنتظر: اتصل بالإسعاف فورًا ({numbers}). لا تقد السيارة بنفسك.",
    },
    "emergency_psy": {
        "fr": "Ce que tu décris est sérieux, et tu ne dois pas rester seul(e) avec ça. Contacte maintenant les urgences ({numbers}) ou une personne de confiance proche de toi, et dis-lui ce que tu ressens.",
        "en": "What you describe is serious, and you should not be alone with it. Contact emergency services now ({numbers}) or someone you trust who is close to you, and tell them how you feel.",
        "ar": "ما تصفه أمر خطير، ولا ينبغي أن تبقى وحدك معه. اتصل الآن بالطوارئ ({numbers}) أو بشخص تثق به وقريب منك، وأخبره بما تشعر به.",
    },
    "vital": {
        "fr": "Cette situation peut être une URGENCE VITALE. Appelle immédiatement les secours ({numbers}). Ne conduis pas toi-même.",
        "en": "This may be a LIFE-THREATENING EMERGENCY. Call emergency services immediately ({numbers}). Do not drive yourself.",
        "ar": "قد تكون هذه حالة طارئة تهدد الحياة. اتصل بالإسعاف فورًا ({numbers}). لا تقد السيارة بنفسك.",
    },
    "questions_intro": {
        "fr": "Pour mieux t'orienter, j'ai besoin de quelques précisions :",
        "en": "To guide you better, I need a few details:",
        "ar": "لأوجّهك بشكل أفضل، أحتاج إلى بعض التوضيحات:",
    },
    "delay_2": {
        "fr": "Consulte un médecin dans les 24 heures.",
        "en": "See a doctor within 24 hours.",
        "ar": "استشر طبيبًا خلال 24 ساعة.",
    },
    "delay_3": {
        "fr": "Prends rendez-vous avec un médecin dans la semaine.",
        "en": "Book an appointment with a doctor this week.",
        "ar": "احجز موعدًا مع طبيب خلال الأسبوع.",
    },
    "delay_4": {
        "fr": "Rien d'urgent : surveille ton état et consulte si les symptômes durent ou s'aggravent.",
        "en": "Nothing urgent: keep an eye on your condition and see a doctor if symptoms last or get worse.",
        "ar": "لا شيء مستعجل: راقب حالتك واستشر طبيبًا إذا استمرت الأعراض أو ازدادت سوءًا.",
    },
    "specialty_advised": {
        "fr": "Spécialité conseillée : **{name}**. {reason}",
        "en": "Suggested specialty: **{name}**. {reason}",
        "ar": "التخصص المقترح: **{name}**. {reason}",
    },
    "call_if": {
        "fr": "Appelle les secours si : {signs}.",
        "en": "Call emergency services if: {signs}.",
        "ar": "اتصل بالإسعاف إذا: {signs}.",
    },
    "triage_fallback": {
        "fr": "L'évaluation automatique n'a pas abouti. Par prudence, consulte un médecin dans les 24 heures.",
        "en": "The automatic assessment did not succeed. To be safe, see a doctor within 24 hours.",
        "ar": "لم ينجح التقييم الآلي. للاحتياط، استشر طبيبًا خلال 24 ساعة.",
    },
    "fallback_reason": {
        "fr": "Le médecin généraliste est le meilleur premier contact et t'orientera si besoin.",
        "en": "A general practitioner is the best first contact and will refer you if needed.",
        "ar": "الطبيب العام هو أفضل جهة أولى للتواصل وسيوجّهك عند الحاجة.",
    },
    "urgent_reason": {
        "fr": "Situation à prendre en charge immédiatement.",
        "en": "Situation requiring immediate care.",
        "ar": "حالة تتطلب رعاية فورية.",
    },
    "number_warning": {
        "fr": "[ATTENTION] Valeur(s) absente(s) des sources : {values}",
        "en": "[WARNING] Value(s) not found in the sources: {values}",
        "ar": "[تنبيه] قيم غير موجودة في المصادر: {values}",
    },
    "a_disclaimer": {
        "fr": "Cette lecture est une aide à la compréhension, pas un diagnostic. Une valeur hors norme n'indique pas forcément un problème : seul un médecin peut l'interpréter avec ton dossier complet.",
        "en": "This reading is an aid to understanding, not a diagnosis. An out-of-range value does not necessarily mean a problem: only a doctor can interpret it with your full record.",
        "ar": "هذه القراءة مساعدة على الفهم وليست تشخيصًا. القيمة الخارجة عن المعدل لا تعني بالضرورة وجود مشكلة: الطبيب وحده يستطيع تفسيرها مع ملفك الكامل.",
    },
    "a_all_ok": {
        "fr": "Toutes les valeurs dont la norme est indiquée sont dans les limites du document.",
        "en": "All values with a stated reference range are within the document's limits.",
        "ar": "جميع القيم التي ذُكر معدلها ضمن حدود الوثيقة.",
    },
    "a_unavailable": {
        "fr": "L'explication automatique est indisponible. Montre ces résultats à ton médecin.",
        "en": "The automatic explanation is unavailable. Show these results to your doctor.",
        "ar": "الشرح الآلي غير متاح. أظهر هذه النتائج لطبيبك.",
    },
    "a_not_pdf": {
        "fr": "Ce fichier n'a pas pu être lu comme un PDF.",
        "en": "This file could not be read as a PDF.",
        "ar": "تعذّرت قراءة هذا الملف كملف PDF.",
    },
    "a_no_text": {
        "fr": "Ce PDF ne contient pas de texte (scan ou photo). La lecture des images arrive dans une prochaine étape.",
        "en": "This PDF contains no text (scan or photo). Reading images will come in a later step.",
        "ar": "لا يحتوي هذا الملف على نص (مسح ضوئي أو صورة). ستتوفر قراءة الصور في مرحلة لاحقة.",
    },
    "a_no_values": {
        "fr": "Aucune analyse chiffrée n'a pu être extraite de ce document.",
        "en": "No numerical test result could be extracted from this document.",
        "ar": "تعذّر استخراج أي نتيجة تحليل رقمية من هذه الوثيقة.",
    },
    "a_summary": {
        "fr": "J'ai analysé le bilan : {n} analyses lues, {k} hors des normes du document.",
        "en": "I analysed the report: {n} tests read, {k} outside the document's reference ranges.",
        "ar": "حلّلتُ التقرير: تمت قراءة {n} تحليلًا، منها {k} خارج معدلات الوثيقة.",
    },
}

# Noms des spécialités (le français sert d'identifiant)
SPECIALTIES = {
    "Médecin généraliste": {"en": "General practitioner", "ar": "طبيب عام"},
    "Cardiologie": {"en": "Cardiology", "ar": "أمراض القلب"},
    "Neurologie": {"en": "Neurology", "ar": "أمراض الأعصاب"},
    "Pneumologie": {"en": "Pulmonology", "ar": "أمراض الرئة والجهاز التنفسي"},
    "Endocrinologie-diabétologie": {"en": "Endocrinology and diabetology", "ar": "الغدد الصماء والسكري"},
    "Gastro-entérologie": {"en": "Gastroenterology", "ar": "أمراض الجهاز الهضمي"},
    "ORL": {"en": "ENT (ear, nose, throat)", "ar": "الأنف والأذن والحنجرة"},
    "Dermatologie": {"en": "Dermatology", "ar": "الأمراض الجلدية"},
    "Rhumatologie / Orthopédie": {"en": "Rheumatology / Orthopaedics", "ar": "الروماتيزم وجراحة العظام"},
    "Pédiatrie": {"en": "Paediatrics", "ar": "طب الأطفال"},
    "Gynécologie-obstétrique": {"en": "Gynaecology and obstetrics", "ar": "أمراض النساء والتوليد"},
    "Psychiatrie / Psychologie": {"en": "Psychiatry / Psychology", "ar": "الطب النفسي وعلم النفس"},
    "Urologie-Néphrologie": {"en": "Urology and nephrology", "ar": "المسالك البولية وأمراض الكلى"},
    "Ophtalmologie": {"en": "Ophthalmology", "ar": "طب العيون"},
    "Urgences": {"en": "Emergency department", "ar": "المستعجلات"},
}


def tr(lang: str, key: str, **kw) -> str:
    entry = M[key]
    text = entry.get(norm_lang(lang)) or entry["fr"]
    return text.format(**kw) if kw else text


def numbers(lang: str) -> str:
    return NUMBERS[norm_lang(lang)]


def specialty_name(name: str, lang: str) -> str:
    lang = norm_lang(lang)
    if lang == "fr":
        return name
    return SPECIALTIES.get(name, {}).get(lang, name)


def question_prefixes() -> tuple:
    """Début des messages de questions de suivi, dans toutes les langues."""
    return tuple(M["questions_intro"][lang].split(",")[0].split(":")[0][:18] for lang in LANGS)


def is_no_info(text: str) -> bool:
    t = (text or "").strip()
    return any(t.startswith(M["no_info"][lang][:20]) for lang in LANGS)
