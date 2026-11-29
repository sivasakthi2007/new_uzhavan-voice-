"""Tamil Unicode, colloquial dialect, Tanglish, and spelling-variation normalization service."""
import re
from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class NormalizedTextResult:
    original_transcript: str
    normalized_meaning: str
    normalized_tokens: List[str]
    detected_language: str
    normalization_signals: List[str]


# Careful non-destructive token dictionary: never merges distinct words (e.g., nel vs ell)
COLLOQUIAL_AND_TANGLISH_MAP: Dict[str, str] = {
    # Pronouns / connectors
    "en": "என்",
    "ennoda": "என்",
    "enga": "எங்கள்",
    "naan": "நான்",
    # Crops
    "nel": "நெல்",
    "nellu": "நெல்",
    "nell": "நெல்",
    "நெல்லு": "நெல்",
    "paddy": "நெல்",
    "rice": "நெல்",
    "vazhai": "வாழை",
    "valai": "வாழை",
    "vaazhai": "வாழை",
    "thakkali": "தக்காளி",
    "thakali": "தக்காளி",
    "takali": "தக்காளி",
    "nilakadalai": "நிலக்கடலை",
    "kadalai": "நிலக்கடலை",
    "paruthi": "பருத்தி",
    "paruththi": "பருத்தி",
    "karumbu": "கரும்பு",
    "karumpu": "கரும்பு",
    "cholam": "சோளம்",
    "solam": "சோளம்",
    "milagai": "மிளகாய்",
    "mulagai": "மிளகாய்",
    "thengai": "தென்னை",
    "thennai": "தென்னை",
    "ulundhu": "உளுந்து",
    "ulundu": "உளுந்து",
    # Plant / farm terms
    "payir": "பயிர்",
    "payiru": "பயிர்",
    "chedi": "செடி",
    "chedigal": "செடிகள்",
    "chediyil": "செடியில்",
    "ilai": "இலை",
    "elai": "இலை",
    "thandu": "தண்டு",
    "ver": "வேர்",
    "veer": "வேர்",
    "kathi": "கதிர்",
    "kathir": "கதிர்",
    "thanni": "தண்ணீர்",
    "thani": "தண்ணீர்",
    "thanneer": "தண்ணீர்",
    "தண்ணி": "தண்ணீர்",
    "uram": "உரம்",
    "marunthu": "மருந்து",
    "mann": "மண்",
    "nilam": "நிலம்",
    "vayal": "வயல்",
    # Symptoms & colloquial color/state verbs
    "manjal": "மஞ்சள்",
    "manjala": "மஞ்சளாக",
    "manjalaa": "மஞ்சளாக",
    "மஞ்சளா": "மஞ்சளாக",
    "yellow": "மஞ்சள்",
    "yello": "மஞ்சள்",
    "yelow": "மஞ்சள்",
    "color": "நிறம்",
    "colour": "நிறம்",
    "kalara": "நிறமாக",
    "கலரா": "நிறமாக",
    "கலர்": "நிறம்",
    "maaruthu": "மாறுகிறது",
    "maruthu": "மாறுகிறது",
    "maari": "மாறி",
    "maaripochu": "மாறிவிட்டது",
    "மாறுது": "மாறுகிறது",
    "மாறிப்போச்சு": "மாறிவிட்டது",
    "poiduchu": "ஆகிவிட்டது",
    "pochu": "ஆகிவிட்டது",
    "irukku": "உள்ளது",
    "iruku": "உள்ளது",
    "irukuthu": "உள்ளது",
    "aachu": "ஆகிறது",
    "aaguthu": "ஆகிறது",
    "pulli": "புள்ளி",
    "karugal": "கருகல்",
    "karuguthu": "கருகுகிறது",
    "vaadal": "வாடல்",
    "vaaduthu": "வாடுகிறது",
    "suruttu": "சுருட்டு",
    "surundu": "சுருண்டு",
    "poochi": "பூச்சி",
    "puchi": "பூச்சி",
    "puzhu": "புழு",
    "puluvu": "புழு",
    "azhugal": "அழுகல்",
    "alugal": "அழுகல்",
    # Time / quantity
    "naal": "நாள்",
    "naala": "நாளாக",
    "naatkal": "நாட்கள்",
    "மூணு": "மூன்று",
    "moonu": "மூன்று",
    "rendu": "இரண்டு",
    "anju": "ஐந்து",
    "neththu": "நேற்று",
    "nethu": "நேற்று",
    "நேத்து": "நேற்று",
    "sila": "சில",
    "konjam": "கொஞ்சம்",
    "mattum": "மட்டும்",
    "ella": "எல்லா",
    # Operations & queries
    "vilai": "விலை",
    "rate": "விலை",
    "price": "விலை",
    "sandhai": "சந்தை",
    "market": "சந்தை",
    "mazhai": "மழை",
    "veyil": "வெயில்",
    "aruvadai": "அறுவடை",
    "harvest": "அறுவடை",
    "panam": "பணம்",
    "payment": "பணம்",
    "order": "ஆர்டர்",
    "vandi": "வாகனம்",
    "transport": "போக்குவரத்து",
    "expert": "நிபுணர்",
    "doctor": "நிபுணர்",
    "vanakkam": "வணக்கம்",
}

PHRASE_PATTERNS: List[Tuple[str, str]] = [
    ("en nel payir yellow ah maaruthu", "என் நெல் பயிர் மஞ்சளாக மாறுகிறது"),
    ("nel payir yellow ah irukku", "நெல் பயிர் மஞ்சளாக உள்ளது"),
    ("nel manjala poiduchu", "நெல் பயிர் மஞ்சளாக மாறிவிட்டது"),
    ("yellow ah irukku", "மஞ்சளாக உள்ளது"),
    ("yellow ah maaruthu", "மஞ்சளாக மாறுகிறது"),
    ("leaf problem irukku", "இலை பிரச்சனை உள்ளது"),
    ("sila chedigalil mattum", "சில செடிகளில் மட்டும்"),
    ("konjam chediyil mattum", "சில செடிகளில் மட்டும்"),
    ("ella chediyilum", "எல்லா செடிகளிலும்"),
]

TANGLISH_MARKERS = {
    "payir", "payiru", "nel", "nellu", "nell", "maaruthu", "maruthu", "irukku", "iruku",
    "aachu", "aaguthu", "naal", "naala", "mattum", "chedi", "chedigal", "thanni", "thani",
    "ilai", "elai", "poochi", "puzhu", "manjal", "manjala", "vazhai", "thakkali",
    "poiduchu", "uram", "vilai", "sandhai", "aruvadai", "vanakkam", "kalara", "nethu",
}


class TamilTanglishNormalizer:
    """Normalizes Tamil, colloquial Tamil, and Tanglish while preserving original input."""

    @staticmethod
    def collapse_repeated_letters(text: str) -> str:
        # Collapse 3+ repeated Latin chars (e.g., yelllloww -> yelloww -> handled by lexicon/fuzzy)
        return re.sub(r"([a-zA-Z])\1{2,}", r"\1\1", text)

    @staticmethod
    def detect_language(text: str) -> str:
        has_tamil = bool(re.search(r"[\u0B80-\u0BFF]", text))
        has_latin = bool(re.search(r"[A-Za-z]", text))
        if has_tamil and has_latin:
            return "tamil_english_mixed"
        if has_tamil:
            return "ta"
        tokens = set(re.findall(r"[a-z]+", text.lower()))
        if tokens & TANGLISH_MARKERS or any(
            w in text.lower() for w in ("maaruthu", "poiduchu", "irukku", "manjala", "chedi")
        ):
            return "tanglish"
        return "en"

    def normalize(self, text: str) -> NormalizedTextResult:
        original = text
        cleaned = re.sub(r"\s+", " ", text.strip())
        collapsed = self.collapse_repeated_letters(cleaned)
        lowered = collapsed.lower()
        signals: List[str] = []

        if collapsed != cleaned:
            signals.append("collapsed_repeated_letters")

        # Phrase-level canonicalization
        meaning = lowered
        for src, tgt in PHRASE_PATTERNS:
            if src in meaning:
                meaning = meaning.replace(src, tgt)
                signals.append(f"phrase:{src}")

        # Token-level colloquial & Tanglish mapping
        raw_tokens = re.findall(r"[a-zA-Z0-9\u0B80-\u0BFF]+", meaning)
        mapped_tokens: List[str] = []
        for tok in raw_tokens:
            # Strip common Tanglish suffix particles cautiously (-ah, -la, -oda) if base is known
            mapped = COLLOQUIAL_AND_TANGLISH_MAP.get(tok)
            if not mapped and tok.isascii() and len(tok) > 4:
                for suffix in ("aa", "ah", "la", "oda", "oda"):
                    if tok.endswith(suffix):
                        stem = tok[: -len(suffix)]
                        if stem in COLLOQUIAL_AND_TANGLISH_MAP:
                            mapped = COLLOQUIAL_AND_TANGLISH_MAP[stem]
                            signals.append(f"suffix_stem:{tok}->{stem}")
                            break
            if mapped:
                mapped_tokens.append(mapped)
                if mapped != tok:
                    signals.append(f"{tok}->{mapped}")
            else:
                mapped_tokens.append(tok)

        normalized_meaning = " ".join(mapped_tokens).strip() or cleaned
        lang = self.detect_language(cleaned)
        return NormalizedTextResult(
            original_transcript=original,
            normalized_meaning=normalized_meaning,
            normalized_tokens=mapped_tokens,
            detected_language=lang,
            normalization_signals=signals[:12],
        )
