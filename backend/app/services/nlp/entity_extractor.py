"""Error-tolerant agricultural entity extraction with uncertainty marking."""
import difflib
import re
from typing import Any, Dict, List, Optional, Tuple

from app.schemas.domain import ExtractedEntities


CROP_LEXICON: Dict[str, List[str]] = {
    "paddy": ["நெல்", "நெல்லு", "nel", "nellu", "nell", "paddy", "rice", "samba", "kuruvai", "thaladi", "adt"],
    "banana": ["வாழை", "வாழைப்பழம்", "vazhai", "valai", "vaazhai", "banana", "poovan", "nendran", "robusta"],
    "tomato": ["தக்காளி", "thakkali", "thakali", "takali", "tomato"],
    "groundnut": ["நிலக்கடலை", "கடலை", "nilakadalai", "kadalai", "groundnut", "peanut"],
    "cotton": ["பருத்தி", "paruthi", "paruththi", "cotton"],
    "sugarcane": ["கரும்பு", "karumbu", "karumpu", "sugarcane", "cane"],
    "maize": ["சோளம்", "மக்காச்சோளம்", "cholam", "solam", "makkacholam", "maize", "corn"],
    "chilli": ["மிளகாய்", "milagai", "mulagai", "chilli", "chili"],
    "coconut": ["தென்னை", "thengai", "thennai", "coconut"],
    "blackgram": ["உளுந்து", "ulundhu", "ulundu", "blackgram"],
}

VARIETY_PATTERN = re.compile(r"\b(ADT\s*\d+|CO\s*\d+|CR\s*\d+|BPT\s*\d+|PKM\s*\d+|ponni|poovan|nendran)\b", re.I)

SYMPTOM_LEXICON: Dict[str, List[str]] = {
    "yellowing leaves": [
        "மஞ்சளாக", "மஞ்சளா", "மஞ்சள்", "manjala", "manjalaa", "manjal", "yellow", "yellowing", "yello", "yelow", "chlorosis"
    ],
    "leaf color change": ["நிறம் மாறி", "கலர் மாறி", "கலரா", "color change", "colour change"],
    "leaf spots": ["புள்ளி", "புள்ளிகள்", "pulli", "spot", "spots", "பழுப்பு"],
    "leaf curling": ["சுருட்டு", "சுருண்டு", "suruttu", "surundu", "curl", "curling", "curled"],
    "leaf blight / drying": ["கருகல்", "கருகுது", "காய்ந்து", "karugal", "karuguthu", "karugiruchu", "blight", "drying", "dry"],
    "wilting": ["வாடல்", "வாடுது", "vaadal", "vaaduthu", "wilt", "wilting", "drooping"],
    "pest / insect attack": ["பூச்சி", "புழு", "poochi", "puchi", "puzhu", "puluvu", "worm", "borer", "hopper", "insect"],
    "stunted growth": ["வளர்ச்சி இல்லை", "குட்டை", "stunted", "valarchi illai"],
    "root rot": ["வேர் அழுகல்", "அழுகல்", "azhugal", "alugal", "rot", "rotting"],
}

PART_LEXICON: Dict[str, List[str]] = {
    "leaves": ["இலை", "இலையில்", "இலைகள்", "ilai", "elai", "leaf", "leaves"],
    "stem": ["தண்டு", "thandu", "stem", "culm"],
    "root": ["வேர்", "ver", "veer", "root", "roots"],
    "fruit / pod": ["காய்", "பழம்", "kaai", "pazham", "fruit", "pod", "boll"],
    "flower": ["பூ", "poo", "flower", "panicle", "கதிர்", "kathir"],
}

TAMIL_NUMBER_WORDS: Dict[str, int] = {
    "ஒன்று": 1, "ஒரு": 1, "onnu": 1, "oru": 1,
    "இரண்டு": 2, "ரெண்டு": 2, "rendu": 2,
    "மூன்று": 3, "மூணு": 3, "moonu": 3,
    "நான்கு": 4, "நாலு": 4, "naalu": 4,
    "ஐந்து": 5, "அஞ்சு": 5, "anju": 5,
    "ஆறு": 6, "aaru": 6,
    "ஏழு": 7, "ezhu": 7,
    "பத்து": 10, "paththu": 10,
}

GROWTH_STAGE_LEXICON: Dict[str, List[str]] = {
    "nursery / seedling": ["நாற்றங்கால்", "நாற்று", "seedling", "nursery", "naathu"],
    "tillering / vegetative": ["தூர் பிடிக்கும்", "வளர்ச்சி", "tillering", "vegetative"],
    "flowering / panicle": ["பூக்கும்", "கதிர்", "flowering", "panicle", "booting"],
    "maturity / harvest ready": ["அறுவடை", "முதிர்ச்சி", "maturity", "harvest"],
}

SOIL_LEXICON: Dict[str, List[str]] = {
    "clay / alluvial": ["களிமண்", "வண்டல்", "clay", "alluvial"],
    "red loam": ["செம்மண்", "red soil", "red loam"],
    "sandy loam": ["மணல்", "sandy"],
    "black cotton soil": ["கரிசல்", "black soil"],
}

URGENCY_KEYWORDS = [
    "உடனே", "அவசரம்", "வேகமாக பரவுது", "முழுவதும்", "எல்லாம்", "காய்ந்து போச்சு",
    "urgent", "immediately", "spreading fast", "dying", "severe", "romba",
]


def _fuzzy_match_token(token: str, candidate: str) -> Tuple[bool, float]:
    if token == candidate:
        return True, 1.0
    if candidate in token and len(candidate) >= 4:
        return True, 0.92
    if len(token) >= 5 and len(candidate) >= 5 and token.isascii() and candidate.isascii():
        # Guard first character on short words to avoid false positives like hello~yello or order~borer
        if len(token) <= 6 and token[0] != candidate[0]:
            return False, 0.0
        ratio = difflib.SequenceMatcher(None, token, candidate).ratio()
        if ratio >= 0.85:
            return True, round(ratio, 3)
    return False, 0.0


class AgriculturalEntityExtractor:
    """Extracts structured agricultural entities and flags uncertain values instead of fabricating."""

    def extract(
        self,
        original_text: str,
        normalized_meaning: str,
        expected_field: Optional[str] = None,
        known_entities: Optional[Dict[str, Any]] = None,
        uncertain_words: Optional[List[Dict[str, Any]]] = None,
    ) -> Tuple[ExtractedEntities, float]:
        entities = ExtractedEntities(**(known_entities or {}))
        combined = f"{original_text} {normalized_meaning}".lower()
        tokens = re.findall(r"[a-zA-Z0-9\u0B80-\u0BFF]+", combined)
        uncertain_token_set = {u["word"].lower() for u in (uncertain_words or []) if u.get("word")}
        conf_signals: List[float] = []

        orig_tokens = re.findall(r"[a-zA-Z0-9\u0B80-\u0BFF]+", original_text.lower())

        # 1. Crop name (check original_text tokens first so uncertain ASR tokens are never masked by normalization)
        for canonical, variants in CROP_LEXICON.items():
            matched_score = 0.0
            matched_word = ""
            # Check if any uncertain spoken word matches this crop
            for utok in orig_tokens:
                if utok in uncertain_token_set and (
                    utok in variants or any(_fuzzy_match_token(utok, v)[0] for v in variants if v.isascii())
                ):
                    entities.uncertain_entities["crop_name"] = {
                        "candidate": canonical,
                        "spoken_word": utok,
                        "reason": "low_asr_word_confidence",
                    }
                    matched_score = -1.0
                    conf_signals.append(0.50)
                    break
            if matched_score < 0:
                break

            for v in variants:
                if any(tok == v for tok in tokens) or (len(v) >= 4 and v in combined):
                    matched_score = 0.95
                    matched_word = v
                    break
                for tok in tokens:
                    ok, sc = _fuzzy_match_token(tok, v)
                    if ok and sc > matched_score:
                        matched_score = sc
                        matched_word = tok
            if matched_score > 0:
                if matched_word in uncertain_token_set:
                    entities.uncertain_entities["crop_name"] = {
                        "candidate": canonical,
                        "spoken_word": matched_word,
                        "reason": "low_asr_word_confidence",
                    }
                    conf_signals.append(0.50)
                else:
                    entities.crop_name = canonical
                    conf_signals.append(matched_score)
                break

        # 2. Crop variety
        var_m = VARIETY_PATTERN.search(original_text)
        if var_m:
            entities.crop_variety = var_m.group(1).upper()
            conf_signals.append(0.92)

        # 3. Symptoms
        found_symptoms = list(entities.reported_symptoms or [])
        for canonical, variants in SYMPTOM_LEXICON.items():
            matched = any(v in combined for v in variants) or any(
                _fuzzy_match_token(tok, v)[0] for tok in tokens for v in variants if v.isascii()
            )
            if matched and canonical not in found_symptoms:
                # Avoid adding generic "leaf color change" if specific "yellowing leaves" already captured
                if canonical == "leaf color change" and "yellowing leaves" in found_symptoms:
                    continue
                found_symptoms.append(canonical)
                conf_signals.append(0.90)
        entities.reported_symptoms = found_symptoms

        # 4. Plant parts
        found_parts = list(entities.affected_plant_parts or [])
        for canonical, variants in PART_LEXICON.items():
            if any(v in combined for v in variants) and canonical not in found_parts:
                found_parts.append(canonical)
        entities.affected_plant_parts = found_parts

        # 5. Duration vs Crop Age
        # Distinguish "3 naala / மூணு நாள்" (symptom duration) vs "35 நாட்கள் / nadavu seidhu 35 naal" (crop age)
        duration_val = self._extract_duration_phrase(combined, expected_field)
        if duration_val:
            num_match = re.search(r"(\d+)", duration_val)
            num_val = int(num_match.group(1)) if num_match else 0
            is_crop_age_context = (
                any(k in combined for k in ["நடவு", "nadavu", "sowing", "planted", "transplanted"])
                or num_val >= 14
            )
            if is_crop_age_context:
                entities.crop_age = duration_val
            else:
                entities.symptom_duration = duration_val
            conf_signals.append(0.92)

        # 6. Land area ("2 acre", "3.5 ஏக்கர்")
        area_m = re.search(r"\b(\d+(?:\.\d+)?)\s*(ஏக்கர்|acres?|cents?|சென்ட்)\b", combined)
        if area_m:
            unit = "acres" if any(u in area_m.group(2) for u in ["acre", "ஏக்கர்"]) else "cents"
            entities.land_area = f"{area_m.group(1)} {unit}"
            conf_signals.append(0.95)

        # 7. Growth stage
        for stage, kws in GROWTH_STAGE_LEXICON.items():
            if any(k in combined for k in kws):
                entities.growth_stage = stage
                conf_signals.append(0.88)
                break

        # 8. Symptom distribution
        some_markers = ["சில", "கொஞ்சம்", "sila", "konjam", "some", "few", "patches", "patch", "ஒரு பகுதி"]
        all_markers = ["எல்லா", "முழு", "ella", "ellam", "full", "all", "entire", "whole"]
        if any(m in combined for m in some_markers):
            entities.symptom_distribution = "localized (some plants)"
            conf_signals.append(0.90)
        elif any(m in combined for m in all_markers):
            entities.symptom_distribution = "widespread (most/all plants)"
            conf_signals.append(0.90)
        elif expected_field == "symptom_distribution" and len(original_text.strip()) > 1:
            entities.symptom_distribution = original_text.strip()
            conf_signals.append(0.80)

        # 9. Irrigation & water condition
        if any(w in combined for w in ["தேங்கி", "அதிக தண்ணீர்", "stagnant", "flooded", "waterlogged", "romba thanni"]):
            entities.water_condition = "waterlogged / excess standing water"
            entities.irrigation_info = "excess water / drainage needed"
        elif any(w in combined for w in ["காய்ந்து", "தண்ணீர் இல்லை", "dry", "drought", "no water", "thanni illa"]):
            entities.water_condition = "dry / moisture deficit"
            entities.irrigation_info = "moisture deficit"
        elif any(w in combined for w in ["சொட்டு நீர்", "drip"]):
            entities.irrigation_info = "drip irrigation"
        elif any(w in combined for w in ["நல்லா", "சரியாக", "normal", "adequate", "nalla"]):
            entities.water_condition = "adequate"
            entities.irrigation_info = "adequate"
        elif expected_field == "water_condition" and len(original_text.strip()) > 1:
            entities.water_condition = original_text.strip()

        # 10. Soil info
        for soil, kws in SOIL_LEXICON.items():
            if any(k in combined for k in kws):
                entities.soil_info = soil
                break

        # 11. Previous treatment / fertilizer
        if any(f in combined for f in ["urea", "யூரியா", "dap", "டிஏபி", "potash", "npk", "மருந்து அடிச்சேன்", "தெளிச்சேன்"]):
            entities.previous_treatment = original_text.strip()
            if any(f in combined for f in ["urea", "யூரியா", "dap", "potash", "npk"]):
                entities.fertilizer_used = original_text.strip()

        # 12. Urgency indicators
        urg = list(entities.urgency_indicators or [])
        for uk in URGENCY_KEYWORDS:
            if uk in combined and uk not in urg:
                urg.append(uk)
        entities.urgency_indicators = urg

        entity_conf = round(sum(conf_signals) / len(conf_signals), 4) if conf_signals else 0.55
        return entities, entity_conf

    def _extract_duration_phrase(self, text: str, expected_field: Optional[str]) -> Optional[str]:
        # Numeric + unit ("35 நாட்கள்", "3 naala", "2 weeks")
        m = re.search(
            r"\b(\d{1,3})\s*(நாள்|நாளா|நாளாக|நாட்கள்|naal|naala|naatkal|days?|day|வாரங்கள்|வாரம்|weeks?|மாதம்|மாசம்|months?)\b",
            text,
        )
        if m:
            num = m.group(1)
            unit = m.group(2)
            if any(u in unit for u in ["மாத", "மாச", "month"]):
                return f"{num} months"
            if any(u in unit for u in ["வார", "week"]):
                return f"{num} weeks"
            return f"{num} days"

        # Tamil / Tanglish number words ("மூணு நாள்", "moonu naal", "rendu naala")
        for word, val in TAMIL_NUMBER_WORDS.items():
            if re.search(rf"{word}\s*(நாள்|நாளா|நாளாக|நாட்கள்|naal|naala|days?|வாரம்|week|மாதம்|மாசம்)", text):
                if "வாரம்" in text or "week" in text:
                    return f"{val} weeks"
                if "மாத" in text or "மாச" in text:
                    return f"{val} months"
                return f"{val} days"

        # Bare number when replying to crop_age or symptom_duration
        if expected_field in {"crop_age", "symptom_duration"}:
            bare = re.search(r"\b(\d{1,3})\b", text)
            if bare:
                return f"{bare.group(1)} days"
            for word, val in TAMIL_NUMBER_WORDS.items():
                if word in text:
                    return f"{val} days"
        return None
