"""Tamil, colloquial Tamil, and Tanglish normalization + entity/intent engine."""
import difflib
import re
from typing import Any, Dict, List, Optional, Tuple

from app.schemas.domain import ExtractedEntities, NLPAnalysisResult


# Crop vocabulary across Tamil, Tanglish (with common misspellings), and English
CROP_LEXICON: Dict[str, List[str]] = {
    "paddy": ["நெல்", "நெல்லு", "nel", "nellu", "nell", "paddy", "rice", "samba", "kuruvai", "thaladi", "adt"],
    "banana": ["வாழை", "வாழைப்பழம்", "vazhai", "valai", "banana", "poovan", "nendran", "robusta"],
    "tomato": ["தக்காளி", "thakkali", "thakali", "takali", "tomato"],
    "groundnut": ["நிலக்கடலை", "கடலை", "nilakadalai", "kadalai", "groundnut", "peanut"],
    "cotton": ["பருத்தி", "paruthi", "paruththi", "cotton"],
    "sugarcane": ["கரும்பு", "karumbu", "karumpu", "sugarcane", "cane"],
    "maize": ["சோளம்", "மக்காச்சோளம்", "cholam", "solam", "makkacholam", "maize", "corn"],
    "chilli": ["மிளகாய்", "milagai", "mulagai", "chilli", "chili"],
    "coconut": ["தென்னை", "thengai", "thennai", "coconut"],
    "blackgram": ["உளுந்து", "ulundhu", "ulundu", "blackgram", "black gram"],
}

SYMPTOM_LEXICON: Dict[str, List[str]] = {
    "yellowing leaves": [
        "மஞ்சளாக", "மஞ்சளா", "மஞ்சள்", "manjala", "manjalaa", "manjal", "yellow", "yellowing", "yello", "chlorosis"
    ],
    "leaf spots": ["புள்ளி", "புள்ளிகள்", "pulli", "spot", "spots", "pachai pulli", "brown spot", "பழுப்பு"],
    "leaf curling": ["சுருட்டு", "சுருண்டு", "suruttu", "surundu", "curl", "curling", "curled"],
    "leaf blight / drying": ["கருகல்", "கருகுது", "காய்ந்து", "karugal", "karuguthu", "blight", "drying", "dry", "burnt"],
    "wilting": ["வாடல்", "வாடுது", "vaadal", "vaaduthu", "wilt", "wilting", "drooping"],
    "pest / insect attack": ["பூச்சி", "புழு", "poochi", "puchi", "puzhu", "puluvu", "worm", "borer", "hopper", "bug", "insect"],
    "stunted growth": ["வளர்ச்சி இல்லை", "குட்டை", "stunted", "valarchi illai", "small plants"],
    "root rot": ["வேர் அழுகல்", "அழுகல்", "azhugal", "alugal", "rot", "rotting"],
}

PART_LEXICON: Dict[str, List[str]] = {
    "leaves": ["இலை", "இலையில்", "இலைகள்", "ilai", "elai", "leaf", "leaves"],
    "stem": ["தண்டு", "thandu", "stem", "culm"],
    "root": ["வேர்", "ver", "veer", "root", "roots"],
    "fruit / pod": ["காய்", "பழம்", "kaai", "pazham", "fruit", "pod", "boll"],
    "flower": ["பூ", "poo", "flower", "panicle", "கதிர்", "kathir"],
}

TANGLISH_PHRASE_MAP: List[Tuple[str, str]] = [
    ("en nel payir yellow ah maaruthu", "என் நெல் பயிர் மஞ்சளாக மாறுகிறது"),
    ("nel payir yellow", "நெல் பயிர் மஞ்சளாக"),
    ("yellow ah maaruthu", "மஞ்சளாக மாறுகிறது"),
    ("manjala maaruthu", "மஞ்சளாக மாறுகிறது"),
    ("leaf problem irukku", "இலை பிரச்சனை உள்ளது"),
    ("konjam chediyil mattum", "சில செடிகளில் மட்டும்"),
    ("sila chedigalil mattum", "சில செடிகளில் மட்டும்"),
    ("ella chediyilum", "எல்லா செடிகளிலும்"),
    ("thanni nalla irukku", "தண்ணீர் வசதி நன்றாக உள்ளது"),
    ("thanni romba irukku", "தண்ணீர் தேங்கி உள்ளது"),
    ("naal aachu", "நாட்கள் ஆகிறது"),
    ("naal aaguthu", "நாட்கள் ஆகிறது"),
    ("naatkal", "நாட்கள்"),
]


def detect_language(text: str) -> str:
    has_tamil = bool(re.search(r"[\u0B80-\u0BFF]", text))
    has_latin = bool(re.search(r"[A-Za-z]", text))
    if has_tamil and has_latin:
        return "tamil_english_mixed"
    if has_tamil:
        return "ta"
    # Check Tanglish markers
    lower = text.lower()
    tanglish_markers = [
        "payir", "nel", "nellu", "maaruthu", "irukku", "aachu", "naal", "mattum", "chedi",
        "thanni", "ilai", "poochi", "manjal", "vazhai", "thakkali", "ah", "la", "illa",
    ]
    if any(re.search(rf"\b{m}\b", lower) for m in tanglish_markers) or any(
        m in lower for m in ["maaruthu", "irukku", "chedigal", "payir", "naal"]
    ):
        return "tanglish"
    return "en"


def normalize_text(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", text.strip())
    lower = cleaned.lower()
    for src, tgt in TANGLISH_PHRASE_MAP:
        if src in lower:
            lower = lower.replace(src, tgt)
    # Token-level gentle Tanglish normalization while preserving original sentence elsewhere
    replacements = {
        "en ": "என் ",
        "payir": "பயிர்",
        "nel ": "நெல் ",
        "nellu": "நெல்",
        "yellow": "மஞ்சள்",
        "maaruthu": "மாறுகிறது",
        "irukku": "உள்ளது",
        "naal": "நாட்கள்",
        "days": "நாட்கள்",
        "mattum": "மட்டும்",
        "thanni": "தண்ணீர்",
        "problem": "பிரச்சனை",
        "leaf": "இலை",
        "crop": "பயிர்",
    }
    norm = lower
    for k, v in replacements.items():
        norm = norm.replace(k, v)
    return re.sub(r"\s+", " ", norm).strip()


def _fuzzy_match_token(token: str, candidate: str) -> bool:
    if candidate in token or token == candidate:
        return True
    if len(token) >= 4 and len(candidate) >= 4 and token.isascii() and candidate.isascii():
        return difflib.SequenceMatcher(None, token, candidate).ratio() >= 0.82
    return False


def extract_entities(
    text: str,
    expected_field: Optional[str] = None,
    known_entities: Optional[Dict[str, Any]] = None,
) -> ExtractedEntities:
    entities = ExtractedEntities(**(known_entities or {}))
    lower = text.lower()
    tokens = re.findall(r"[a-zA-Z0-9\u0B80-\u0BFF]+", lower)

    # Crop name
    for canonical, variants in CROP_LEXICON.items():
        if any(v in lower for v in variants) or any(
            _fuzzy_match_token(tok, v) for tok in tokens for v in variants if v.isascii()
        ):
            entities.crop_name = canonical
            break

    # Symptoms
    found_symptoms = list(entities.reported_symptoms or [])
    for canonical, variants in SYMPTOM_LEXICON.items():
        if any(v in lower for v in variants) or any(
            _fuzzy_match_token(tok, v) for tok in tokens for v in variants if v.isascii()
        ):
            if canonical not in found_symptoms:
                found_symptoms.append(canonical)
    entities.reported_symptoms = found_symptoms

    # Plant parts
    found_parts = list(entities.affected_plant_parts or [])
    for canonical, variants in PART_LEXICON.items():
        if any(v in lower for v in variants):
            if canonical not in found_parts:
                found_parts.append(canonical)
    entities.affected_plant_parts = found_parts

    # Crop age extraction (e.g., "35 நாட்கள்", "35 days", "35 naal", "1 month", or numeric reply when expected_field == crop_age)
    age_match = re.search(
        r"\b(\d{1,3})\s*(நாள்|நாட்கள்|naal|naatkal|days?|day|வாரங்கள்|weeks?|மாதம்|மாசம்|months?)\b",
        lower,
    )
    if age_match:
        num = age_match.group(1)
        unit = age_match.group(2)
        if any(u in unit for u in ["மாத", "மாச", "month"]):
            entities.crop_age = f"{num} months"
        elif any(u in unit for u in ["வார", "week"]):
            entities.crop_age = f"{num} weeks"
        else:
            entities.crop_age = f"{num} days"
    elif expected_field == "crop_age":
        bare_num = re.search(r"\b(\d{1,3})\b", lower)
        if bare_num:
            entities.crop_age = f"{bare_num.group(1)} days"
        elif "ஒரு மாச" in lower or "one month" in lower:
            entities.crop_age = "30 days"

    # Symptom distribution extraction
    some_markers = ["சில", "கொஞ்சம்", "sila", "konjam", "some", "few", "patches", "patch", "ஒரு பகுதி"]
    all_markers = ["எல்லா", "முழு", "ella", "ellam", "full", "all", "entire", "whole"]
    if any(m in lower for m in some_markers):
        entities.symptom_distribution = "localized (some plants)"
    elif any(m in lower for m in all_markers):
        entities.symptom_distribution = "widespread (most/all plants)"
    elif expected_field == "symptom_distribution" and len(text.strip()) > 1:
        entities.symptom_distribution = text.strip()

    # Water condition
    if any(w in lower for w in ["தேங்கி", "அதிக தண்ணீர்", "stagnant", "flooded", "waterlogged", "romba thanni"]):
        entities.water_condition = "waterlogged / excess standing water"
    elif any(w in lower for w in ["காய்ந்து", "தண்ணீர் இல்லை", "dry", "drought", "no water", "thanni illa"]):
        entities.water_condition = "dry / moisture deficit"
    elif any(w in lower for w in ["நல்லா", "சரியாக", "normal", "adequate", "nalla"]):
        entities.water_condition = "adequate"
    elif expected_field == "water_condition" and len(text.strip()) > 1:
        entities.water_condition = text.strip()

    # Land area
    area_match = re.search(r"\b(\d+(?:\.\d+)?)\s*(ஏக்கர்|acre|acres|சென்ட்|cent|cents)\b", lower)
    if area_match:
        entities.land_area = f"{area_match.group(1)} {area_match.group(2)}"

    # Fertilizer / previous treatment
    if any(f in lower for f in ["urea", "யூரியா", "dap", "டிஏபி", "potash", "பொட்டாஷ்", "npk"]):
        entities.fertilizer_used = text.strip()

    return entities


def classify_intent(
    text: str,
    entities: ExtractedEntities,
    expected_field: Optional[str] = None,
) -> Tuple[str, float]:
    lower = text.lower()

    if expected_field:
        # Context-dependent short reply to previous question
        if entities.reported_symptoms or entities.crop_name:
            return ("follow_up", 0.88)
        return ("follow_up", 0.85)

    greetings = ["வணக்கம்", "vanakkam", "hello", "hi", "namaste", "காலை வணக்கம்"]
    if any(g in lower for g in greetings) and len(lower.split()) <= 4:
        return ("greeting", 0.92)

    if any(w in lower for w in ["வழக்கு நிலை", "case status", "support status", "என் புகார்", "ticket", "uzh-"]):
        return ("previous_case_status", 0.9)

    if any(w in lower for w in ["நிபுணர்", "doctor", "expert", "officer", "அதிகாரி"]):
        return ("expert_support", 0.89)

    if any(w in lower for w in ["விலை", "சந்தை", "market", "price", "rate"]):
        return ("market_information", 0.86)

    if any(w in lower for w in ["வாங்குபவர்", "buyer", "sell", "விற்க"]):
        return ("buyer_support", 0.85)

    if any(w in lower for w in ["அறுவடை", "harvest"]):
        return ("harvest_planning", 0.85)

    if any(w in lower for w in ["பூச்சி", "புழு", "poochi", "puzhu", "pest", "borer", "hopper", "worm"]):
        return ("pest_problem", 0.87)

    if any(
        w in lower
        for w in [
            "புள்ளி", "கருகல்", "வாடல்", "சுருட்டு", "spot", "blight", "wilt", "curl", "disease",
            "suruttu", "surundu", "karugal", "vaadal", "pulli",
        ]
    ):
        return ("disease_symptoms", 0.87)

    if any(w in lower for w in ["உரம்", "urea", "dap", "fertilizer", "nutrient", "யூரியா"]):
        return ("fertilizer_question", 0.85)

    if any(w in lower for w in ["தண்ணீர்", "பாசனம்", "water", "irrigation", "thanni"]):
        return ("irrigation_question", 0.85)

    if any(w in lower for w in ["மழை", "வெயில்", "weather", "rain"]):
        return ("weather_question", 0.84)

    if entities.reported_symptoms or any(
        w in lower for w in ["பிரச்சனை", "problem", "maaruthu", "மாறுகிறது", "மாறுது", "damage", "பாதிப்பு"]
    ):
        return ("crop_problem", 0.86)

    if entities.crop_name:
        return ("general_agriculture_question", 0.72)

    return ("unknown", 0.45)


def compute_missing_and_question(
    intent: str,
    entities: ExtractedEntities,
    questions_asked: List[str],
) -> Tuple[List[str], Optional[str], Optional[str], str]:
    """Ask one missing question at a time; never repeat already-asked fields."""
    asked = set(questions_asked)
    missing: List[str] = []

    if intent in {"crop_problem", "pest_problem", "disease_symptoms", "follow_up", "fertilizer_question", "irrigation_question"}:
        if not entities.crop_name:
            missing.append("crop_name")
        if not entities.reported_symptoms and intent in {"crop_problem", "pest_problem", "disease_symptoms"}:
            missing.append("reported_symptoms")
        if not entities.crop_age:
            missing.append("crop_age")
        if not entities.symptom_distribution and intent in {"crop_problem", "pest_problem", "disease_symptoms", "follow_up"}:
            missing.append("symptom_distribution")
        if intent == "irrigation_question" and not entities.water_condition and "water_condition" not in asked:
            missing.append("water_condition")

    question_bank = {
        "crop_name": "இது எந்தப் பயிர் (எ.கா: நெல், வாழை, தக்காளி) என்பதைத் தெரிவிக்க முடியுமா?",
        "reported_symptoms": "பயிரில் என்ன அறிகுறிகள் தெரிகின்றன (மஞ்சளாதல், புள்ளிகள், வாடல் அல்லது பூச்சி)?",
        "crop_age": "பயிர் நடவு செய்து எத்தனை நாட்கள் ஆகிறது?",
        "symptom_distribution": "இந்த அறிகுறி எல்லா செடிகளிலும் இருக்கிறதா அல்லது சில செடிகளில் மட்டும் இருக்கிறதா?",
        "water_condition": "வயலில் தண்ணீர் தேங்கி உள்ளதா அல்லது பாசன நிலை எப்படி உள்ளது?",
    }

    for field in missing:
        if field not in asked and field in question_bank:
            return missing, field, question_bank[field], "ask_clarification"

    if intent == "greeting":
        return [], None, None, "greet_and_listen"
    if intent == "previous_case_status":
        return [], None, None, "retrieve_case_status"
    return missing, None, None, "provide_guidance"


def run_rule_nlp_analysis(
    message: str,
    expected_field: Optional[str] = None,
    known_entities: Optional[Dict[str, Any]] = None,
    questions_asked: Optional[List[str]] = None,
) -> NLPAnalysisResult:
    """Backward-compatible helper wrapping the modular Tamil/Tanglish NLP pipeline."""
    from app.services.nlp.provider import NLPProviderService

    return NLPProviderService().analyze(
        message=message,
        expected_field=expected_field,
        known_entities=known_entities,
        questions_asked=questions_asked,
        allow_remote_microservice=False,
    )
