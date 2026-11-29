"""Configurable Tamil / Tanglish / English Agricultural Vocabulary Registry (Phase 4.1)."""
from copy import deepcopy
from datetime import date, timedelta
import re
from typing import Any, Dict, List, Optional, Tuple


DEFAULT_VOCABULARY: Dict[str, Any] = {
    "crops": {
        "Paddy": {
            "ta": "நெல்",
            "aliases": ["nel", "nellu", "nell", "paddy", "rice", "arisi", "நெல்", "அரிசி", "adt 45", "bpt", "ponni"],
            "default_price_per_kg": 25.0,
        },
        "Coconut": {
            "ta": "தேங்காய்",
            "aliases": ["thengai", "thennai", "coconut", "தேங்காய்", "தென்னை"],
            "default_price_per_kg": 32.0,
        },
        "Banana": {
            "ta": "வாழை",
            "aliases": ["vazhai", "vaalai", "banana", "வாழை", "வாழைப்பழம்"],
            "default_price_per_kg": 28.0,
        },
        "Groundnut": {
            "ta": "நிலக்கடலை",
            "aliases": ["nilakadalai", "kadalai", "groundnut", "peanut", "நிலக்கடலை", "கடலை"],
            "default_price_per_kg": 68.0,
        },
        "Sugarcane": {
            "ta": "கரும்பு",
            "aliases": ["karumbu", "sugarcane", "கரும்பு"],
            "default_price_per_kg": 3.5,
        },
        "Turmeric": {
            "ta": "மஞ்சள்",
            "aliases": ["manjal", "turmeric", "மஞ்சள்"],
            "default_price_per_kg": 115.0,
        },
        "Tomato": {
            "ta": "தக்காளி",
            "aliases": ["thakkali", "tomato", "தக்காளி"],
            "default_price_per_kg": 24.0,
        },
        "Onion": {
            "ta": "வெங்காயம்",
            "aliases": ["vengayam", "onion", "வெங்காயம்"],
            "default_price_per_kg": 36.0,
        },
        "Maize": {
            "ta": "மக்காச்சோளம்",
            "aliases": ["makkacholam", "cholam", "maize", "corn", "மக்காச்சோளம்"],
            "default_price_per_kg": 22.0,
        },
        "Black Gram": {
            "ta": "உளுந்து",
            "aliases": ["ulundhu", "ulundu", "black gram", "urad", "உளுந்து"],
            "default_price_per_kg": 85.0,
        },
    },
    "units": {
        "bag": {"ta": "மூட்டை", "kg_multiplier": 50.0, "aliases": ["moottai", "mottai", "bag", "bags", "மூட்டை", "பைகள்"]},
        "kg": {"ta": "கிலோ", "kg_multiplier": 1.0, "aliases": ["kg", "kilo", "kilogram", "கிலோ"]},
        "quintal": {"ta": "குவிண்டால்", "kg_multiplier": 100.0, "aliases": ["quintal", "quintaal", "குவிண்டால்"]},
        "ton": {"ta": "டன்", "kg_multiplier": 1000.0, "aliases": ["ton", "tonne", "tons", "டன்"]},
    },
    "months": {
        "january": 1, "jan": 1, "ஜனவரி": 1,
        "february": 2, "feb": 2, "பிப்ரவரி": 2,
        "march": 3, "mar": 3, "மார்ச்": 3,
        "april": 4, "apr": 4, "ஏப்ரல்": 4,
        "may": 5, "மே": 5,
        "june": 6, "jun": 6, "ஜூன்": 6,
        "july": 7, "jul": 7, "ஜூலை": 7,
        "august": 8, "aug": 8, "ஆகஸ்ட்": 8,
        "september": 9, "sep": 9, "sept": 9, "செப்டம்பர்": 9,
        "october": 10, "oct": 10, "அக்டோபர்": 10,
        "november": 11, "nov": 11, "நவம்பர்": 11,
        "december": 12, "dec": 12, "டிசம்பர்": 12,
    },
    "tamil_numbers": {
        "onnu": 1, "ondru": 1, "one": 1, "first": 1, "mudhal": 1, "முதல்": 1, "ஒன்று": 1,
        "rendu": 2, "irandu": 2, "two": 2, "second": 2, "rendavathu": 2, "இரண்டு": 2, "இரண்டாவது": 2,
        "moonu": 3, "moondru": 3, "three": 3, "third": 3, "மூன்று": 3,
        "naalu": 4, "naangu": 4, "four": 4, "நான்கு": 4,
        "anju": 5, "aindhu": 5, "five": 5, "ஐந்து": 5,
        "pathu": 10, "ten": 10, "பத்து": 10,
        "pathinaindhu": 15, "pathinaintham": 15, "பதினைந்து": 15,
        "irupathu": 20, "twenty": 20, "இருபது": 20,
        "aimbathu": 50, "fifty": 50, "ஐம்பது": 50,
        "nooru": 100, "hundred": 100, "நூறு": 100,
    },
    "villages_districts": [
        "Thanjavur", "Orathanadu", "Kumbakonam", "Pattukkottai", "Thiruvaiyaru",
        "Trichy", "Tiruvarur", "Nagapattinam", "Madurai", "Coimbatore", "Erode", "Salem",
    ],
}

# Mutable runtime vocabulary registry (updatable without rebuilding app)
_RUNTIME_VOCABULARY: Dict[str, Any] = deepcopy(DEFAULT_VOCABULARY)


def get_vocabulary() -> Dict[str, Any]:
    return _RUNTIME_VOCABULARY


def register_vocabulary_terms(category: str, key: str, entry: Any) -> Dict[str, Any]:
    if category not in _RUNTIME_VOCABULARY:
        _RUNTIME_VOCABULARY[category] = {}
    if isinstance(_RUNTIME_VOCABULARY[category], list):
        if key not in _RUNTIME_VOCABULARY[category]:
            _RUNTIME_VOCABULARY[category].append(key)
    else:
        _RUNTIME_VOCABULARY[category][key] = entry
    return _RUNTIME_VOCABULARY


def detect_crop(text: str) -> Optional[Dict[str, Any]]:
    lowered = (text or "").lower()
    for crop_name, meta in _RUNTIME_VOCABULARY["crops"].items():
        for alias in meta["aliases"]:
            if re.search(rf"(?<!\w){re.escape(alias.lower())}(?!\w)", lowered) or (
                not alias.isascii() and alias in text
            ):
                return {"crop_name": crop_name, "crop_name_ta": meta["ta"], "default_price_per_kg": meta["default_price_per_kg"]}
    return None


def detect_quantity(text: str) -> Optional[Dict[str, Any]]:
    """Extract quantity + unit (e.g. '50 moottai', '250 kg', 'aimbathu moottai')."""
    lowered = (text or "").lower()
    num_val: Optional[float] = None

    m = re.search(r"\b(\d+(?:\.\d+)?)\b", lowered)
    if m:
        num_val = float(m.group(1))
    else:
        for word, val in _RUNTIME_VOCABULARY["tamil_numbers"].items():
            if re.search(rf"(?<!\w){re.escape(word.lower())}(?!\w)", lowered) or (not word.isascii() and word in text):
                num_val = float(val)
                break

    if num_val is None or num_val <= 0:
        return None

    matched_unit = "bag" if any(u in lowered for u in ["moottai", "mottai", "bag", "மூட்டை"]) else "kg"
    multiplier = 50.0 if matched_unit == "bag" else 1.0
    unit_ta = "மூட்டை" if matched_unit == "bag" else "கிலோ"

    for unit_key, meta in _RUNTIME_VOCABULARY["units"].items():
        for alias in meta["aliases"]:
            if alias.lower() in lowered or alias in text:
                matched_unit = unit_key
                multiplier = float(meta["kg_multiplier"])
                unit_ta = meta["ta"]
                break

    return {
        "raw_value": num_val,
        "unit": matched_unit,
        "unit_ta": unit_ta,
        "quantity_kg": round(num_val * multiplier, 2),
    }


def detect_date(text: str, today: Optional[date] = None) -> Optional[str]:
    """Parse ISO dates, relative Tamil/English dates, or month-day expressions into YYYY-MM-DD."""
    ref = today or date.today()
    lowered = (text or "").lower().strip()

    iso = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", lowered)
    if iso:
        return iso.group(1)

    if any(k in lowered for k in ["today", "indru", "inniku", "இன்று"]) or "இன்னைக்கு" in text:
        return ref.isoformat()
    if any(k in lowered for k in ["tomorrow", "naalai", "நாளை"]):
        return (ref + timedelta(days=1)).isoformat()
    if any(k in lowered for k in ["next week", "adutha vaaram", "அடுத்த வாரம்"]):
        return (ref + timedelta(days=7)).isoformat()
    if any(k in lowered for k in ["two weeks", "2 weeks", "rendu vaaram", "இரண்டு வாரம்"]):
        return (ref + timedelta(days=14)).isoformat()

    # Check month + day ("December 15", "December pathinaindham thethi", "Dec 15")
    found_month: Optional[int] = None
    for m_name, m_num in _RUNTIME_VOCABULARY["months"].items():
        if m_name in lowered or m_name in text:
            found_month = m_num
            break

    if found_month:
        day_num: Optional[int] = None
        dm = re.search(r"\b([12]?\d|3[01])\b", lowered)
        if dm:
            day_num = int(dm.group(1))
        else:
            for word, val in _RUNTIME_VOCABULARY["tamil_numbers"].items():
                if (word in lowered or word in text) and 1 <= val <= 31:
                    day_num = val
                    break
        if day_num:
            year = ref.year
            candidate = date(year, found_month, min(day_num, 28 if found_month == 2 else 30 if found_month in {4, 6, 9, 11} else 31))
            if candidate < ref - timedelta(days=2):
                candidate = date(year + 1, candidate.month, candidate.day)
            return candidate.isoformat()

    return None


def detect_location(text: str) -> Optional[str]:
    for loc in _RUNTIME_VOCABULARY["villages_districts"]:
        if loc.lower() in (text or "").lower():
            return loc
    return None


def detect_ordinal_index(text: str) -> Optional[int]:
    lowered = (text or "").lower()
    if any(k in lowered for k in ["first", "mudhal", "1st", "முதல்"]):
        return 0
    if any(k in lowered for k in ["second", "rendavathu", "2nd", "இரண்டாவது"]):
        return 1
    if any(k in lowered for k in ["third", "moondravathu", "3rd", "மூன்றாவது"]):
        return 2
    return None
