"""Semantic Tamil/Tanglish/Mixed intent matcher using bilingual exemplar embeddings."""
import hashlib
import re
from typing import Dict, List, Optional, Tuple

import numpy as np

from app.schemas.domain import ExtractedEntities, NLPIntent, SemanticIntent


EMBED_DIM = 192

# Rich multi-dialect exemplars for semantic similarity (covers paraphrased & colloquial inputs)
INTENT_EXEMPLARS: Dict[SemanticIntent, List[str]] = {
    "CROP_HEALTH_ISSUE": [
        "என் நெல் பயிர் மஞ்சளாக மாறுகிறது",
        "நெல்லு மஞ்சள் கலரா இருக்கு",
        "என் பயிர் கலர் மாறிப்போச்சு",
        "nel payir yellow ah irukku",
        "nel manjala poiduchu",
        "en nel payir yellow ah maaruthu",
        "ilailam karuguthu vaaduthu",
        "chedi ilai pulli vizhundhuruku",
        "பயிரில் பூச்சி விழுந்திருக்கு புழு இருக்கு",
        "பயிர் வாடிப் போச்சு வேர் அழுகல்",
        "leaf problem irukku crop damage",
        "thakkali ilai suruttu irukku",
        "வாழை இலையில் பழுப்பு புள்ளிகள் வருகிறது",
    ],
    "CROP_INFORMATION": [
        "என் நிலத்தில் நெல் சாகுபடி விவரம் பதிவு செய்யணும்",
        "en farm la adt 45 paddy potruken",
        "என்ன பயிர் நடவு செய்யலாம் ரகம் என்ன",
        "crop variety duration details sollunga",
        "என் தோட்டம் 3 ஏக்கர் விவரம்",
    ],
    "FARM_ADVISORY": [
        "நெல் பயிருக்கு எப்போது உரம் போடணும்",
        "எப்போது தண்ணீர் பாய்ச்ச வேண்டும் பாசன ஆலோசனை",
        "how much water irrigation schedule for paddy",
        "மண் வள பரிசோதனை உரம் மேலாண்மை ஆலோசனை",
        "thanni eppo vidanum uram podalama",
    ],
    "WEATHER_QUERY": [
        "இன்று மழை பெய்யுமா வானிலை எப்படி இருக்கும்",
        "நாளை காற்று வெயில் மழை வாய்ப்பு இருக்கா",
        "inalaikku mazhai varuma weather update",
        "rain forecast today tomorrow in village",
    ],
    "MARKET_PRICE_QUERY": [
        "இன்று நெல் சந்தை விலை என்ன",
        "தக்காளி விலை எவ்வளவு போகுது மார்க்கெட் ரேட்",
        "nel market rate enna innaikku",
        "today paddy price per kg quintal in market",
    ],
    "BUYER_REQUIREMENT": [
        "வாங்குபவர் தேவை இருக்கா யாராவது நெல் கேட்கிறார்களா",
        "buyer requirement enna irukku fpo la",
        "any buyer looking for banana or paddy",
    ],
    "SELL_PRODUCE": [
        "என் விளைச்சலை விற்க வேண்டும் FPO மூலம் விற்பனை",
        "en nel aruvadi panniten vikkanum",
        "want to sell my harvested produce through fpo",
    ],
    "HARVEST_UPDATE": [
        "அடுத்த வாரம் அறுவடை ஆரம்பிக்கப் போகிறேன்",
        "intha vaaram harvest mudiyum quantity 2000 kg",
        "aruvadai update podanum expected harvest",
    ],
    "FARMER_REGISTRATION": [
        "புதிய விவசாயி உறுப்பினர் பதிவு செய்யணும்",
        "new farmer registration join fpo",
        "என் பெயரை உழவன்360ல் சேர்க்க வேண்டும்",
    ],
    "EXPERT_SUPPORT": [
        "வேளாண் நிபுணர் அல்லது பயிர் மருத்துவர் பேசணும்",
        "agriculture officer doctor kitta pesanum",
        "need expert help for my crop case",
        "நேரடி நிபுணர் ஆலோசனை வேண்டும்",
    ],
    "ORDER_STATUS": [
        "என் ஆர்டர் நிலை என்ன ஆச்சு",
        "fpo order confirm aacha status enna",
        "check my produce order status",
    ],
    "PAYMENT_STATUS": [
        "என் பணம் வந்துவிட்டதா நிலுவைத் தொகை எவ்வளவு",
        "payment vandhuducha pending amount evlo",
        "when will settlement payment arrive",
    ],
    "LOGISTICS_SUPPORT": [
        "சரக்கு வண்டி போக்குவரத்து ஏற்பாடு செய்யணும்",
        "harvest pickup lorry vehicle eppo varum",
        "need transport logistics from village to hub",
    ],
    "FOLLOW_UP": [
        "நேத்து சொன்ன பிரச்சினை இன்னும் இருக்கு",
        "முன்பு கேட்ட வழக்கின் நிலை என்ன",
        "nethu sonna problem innum sari aagala",
        "previous case update enna aachu",
    ],
    "GENERAL_GREETING": [
        "வணக்கம்",
        "காலை வணக்கம் நலமா",
        "vanakkam hello hi",
        "good morning",
    ],
}

SEMANTIC_TO_LEGACY_INTENT: Dict[SemanticIntent, NLPIntent] = {
    "CROP_HEALTH_ISSUE": "crop_problem",
    "CROP_INFORMATION": "farm_information",
    "FARM_ADVISORY": "general_agriculture_question",
    "WEATHER_QUERY": "weather_question",
    "MARKET_PRICE_QUERY": "market_information",
    "BUYER_REQUIREMENT": "buyer_support",
    "SELL_PRODUCE": "buyer_support",
    "HARVEST_UPDATE": "harvest_planning",
    "FARMER_REGISTRATION": "farm_information",
    "EXPERT_SUPPORT": "expert_support",
    "ORDER_STATUS": "previous_case_status",
    "PAYMENT_STATUS": "previous_case_status",
    "LOGISTICS_SUPPORT": "buyer_support",
    "FOLLOW_UP": "follow_up",
    "GENERAL_GREETING": "greeting",
    "UNKNOWN_INTENT": "unknown",
}

LEGACY_TO_SEMANTIC_INTENT: Dict[str, SemanticIntent] = {
    "crop_problem": "CROP_HEALTH_ISSUE",
    "pest_problem": "CROP_HEALTH_ISSUE",
    "disease_symptoms": "CROP_HEALTH_ISSUE",
    "irrigation_question": "FARM_ADVISORY",
    "fertilizer_question": "FARM_ADVISORY",
    "weather_question": "WEATHER_QUERY",
    "market_information": "MARKET_PRICE_QUERY",
    "harvest_planning": "HARVEST_UPDATE",
    "buyer_support": "BUYER_REQUIREMENT",
    "expert_support": "EXPERT_SUPPORT",
    "farm_information": "CROP_INFORMATION",
    "previous_case_status": "FOLLOW_UP",
    "follow_up": "FOLLOW_UP",
    "general_agriculture_question": "FARM_ADVISORY",
    "greeting": "GENERAL_GREETING",
    "unknown": "UNKNOWN_INTENT",
}


def _embed_text(text: str) -> np.ndarray:
    """Char n-gram + word semantic hash embedding for bilingual Tamil/Tanglish matching."""
    vec = np.zeros(EMBED_DIM, dtype=np.float32)
    cleaned = re.sub(r"\s+", " ", text.lower().strip())
    tokens = re.findall(r"[a-zA-Z0-9\u0B80-\u0BFF]+", cleaned)
    for tok in tokens:
        h = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16)
        vec[h % EMBED_DIM] += 1.5 if ((h >> 8) & 1) == 0 else -1.5
        if len(tok) >= 3:
            for i in range(len(tok) - 2):
                g = tok[i : i + 3]
                gh = int(hashlib.md5(g.encode("utf-8")).hexdigest(), 16)
                vec[gh % EMBED_DIM] += 0.45 if ((gh >> 8) & 1) == 0 else -0.45
    norm = float(np.linalg.norm(vec))
    if norm > 0:
        vec /= norm
    return vec


class SemanticIntentMatcher:
    """Computes semantic similarity against multi-dialect intent exemplars."""

    def __init__(self) -> None:
        self._index: Dict[SemanticIntent, List[np.ndarray]] = {
            intent: [_embed_text(ex) for ex in examples]
            for intent, examples in INTENT_EXEMPLARS.items()
        }

    def score_intents(
        self,
        original_text: str,
        normalized_meaning: str,
        entities: ExtractedEntities,
        expected_field: Optional[str] = None,
    ) -> Tuple[SemanticIntent, float, Dict[str, float]]:
        combined = f"{original_text} {normalized_meaning}".strip()
        q_vec = _embed_text(combined)
        scores: Dict[str, float] = {}

        for intent, vecs in self._index.items():
            best_sim = max(float(np.dot(q_vec, v)) for v in vecs) if vecs else 0.0
            # Scale cosine similarity gently into [0, 1] signal
            scores[intent] = round(max(0.0, min(1.0, best_sim)), 4)

        # Structural semantic boosts (contextual, never brittle exact-string equality)
        lower = combined.lower()
        if expected_field:
            scores["FOLLOW_UP"] = max(scores.get("FOLLOW_UP", 0.0), 0.90)

        if entities.reported_symptoms:
            scores["CROP_HEALTH_ISSUE"] = max(scores.get("CROP_HEALTH_ISSUE", 0.0), 0.86)
        elif entities.crop_name and any(
            w in lower for w in ["பிரச்சனை", "மாறு", "கலர்", "நிறம்", "problem", "damage", "poiduchu", "பழுப்பு", "நோய்", "பூச்சி"]
        ):
            scores["CROP_HEALTH_ISSUE"] = max(scores.get("CROP_HEALTH_ISSUE", 0.0), 0.84)
        elif any(w in lower for w in ["நிறம் மாறி", "கலர் மாறி", "color change", "மஞ்சள்", "வாடி", "கருகி"]):
            scores["CROP_HEALTH_ISSUE"] = max(scores.get("CROP_HEALTH_ISSUE", 0.0), 0.74)

        if any(w in lower for w in ["நேற்று", "நேத்து", "முன்பு", "முன்னாடி", "வழக்கு", "case", "இன்னும் இருக்கு", "nethu"]):
            scores["FOLLOW_UP"] = max(scores.get("FOLLOW_UP", 0.0), 0.85)

        if any(w in lower for w in ["விலை", "சந்தை", "மார்க்கெட்", "vilai", "rate", "price", "market"]):
            scores["MARKET_PRICE_QUERY"] = max(scores.get("MARKET_PRICE_QUERY", 0.0), 0.87)

        if any(w in lower for w in ["மழை", "வானிலை", "mazhai", "weather", "rain"]):
            scores["WEATHER_QUERY"] = max(scores.get("WEATHER_QUERY", 0.0), 0.87)

        if any(w in lower for w in ["பணம்", "நிலுவை", "payment", "panam", "amount", "settlement"]):
            scores["PAYMENT_STATUS"] = max(scores.get("PAYMENT_STATUS", 0.0), 0.86)

        if any(w in lower for w in ["ஆர்டர்", "order"]):
            scores["ORDER_STATUS"] = max(scores.get("ORDER_STATUS", 0.0), 0.85)

        if any(w in lower for w in ["வண்டி", "வாகனம்", "போக்குவரத்து", "lorry", "transport", "pickup"]):
            scores["LOGISTICS_SUPPORT"] = max(scores.get("LOGISTICS_SUPPORT", 0.0), 0.88)

        if any(w in lower for w in ["விற்க", "விற்பனை", "sell", "vikkanum"]):
            scores["SELL_PRODUCE"] = max(scores.get("SELL_PRODUCE", 0.0), 0.85)

        if any(w in lower for w in ["வாங்குபவர்", "buyer"]):
            scores["BUYER_REQUIREMENT"] = max(scores.get("BUYER_REQUIREMENT", 0.0), 0.85)

        if any(w in lower for w in ["அறுவடை", "aruvadai", "harvest"]) and not any(
            w in lower for w in ["வண்டி", "வாகனம்", "போக்குவரத்து", "lorry", "transport", "pickup"]
        ):
            scores["HARVEST_UPDATE"] = max(scores.get("HARVEST_UPDATE", 0.0), 0.85)

        if any(w in lower for w in ["உரம்", "தண்ணீர்", "பாசனம்", "soil health", "irrigation", "uram", "thanni"]) and not entities.reported_symptoms:
            scores["FARM_ADVISORY"] = max(scores.get("FARM_ADVISORY", 0.0), 0.84)

        if any(w in lower for w in ["நிபுணர்", "மருத்துவர்", "அதிகாரி", "expert", "doctor", "officer"]):
            scores["EXPERT_SUPPORT"] = max(scores.get("EXPERT_SUPPORT", 0.0), 0.87)

        if any(w in lower for w in ["வணக்கம்", "vanakkam", "hello", "hi"]) and len(lower.split()) <= 4:
            scores["GENERAL_GREETING"] = max(scores.get("GENERAL_GREETING", 0.0), 0.92)

        ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
        top_intent, top_score = ranked[0]

        if top_score < 0.48:
            return "UNKNOWN_INTENT", round(top_score, 4), scores

        return top_intent, round(top_score, 4), scores  # type: ignore[return-value]

    @staticmethod
    def to_legacy_intent(semantic_intent: SemanticIntent, combined_text: str) -> NLPIntent:
        if semantic_intent == "CROP_HEALTH_ISSUE":
            lower = combined_text.lower()
            if any(w in lower for w in ["பூச்சி", "புழு", "poochi", "puzhu", "pest", "borer", "hopper"]):
                return "pest_problem"
            if any(w in lower for w in ["புள்ளி", "கருகல்", "வாடல்", "சுருட்டு", "spot", "blight", "wilt", "curl", "suruttu", "pulli"]):
                return "disease_symptoms"
            return "crop_problem"
        if semantic_intent == "FARM_ADVISORY":
            lower = combined_text.lower()
            if any(w in lower for w in ["தண்ணீர்", "பாசனம்", "thanni", "water", "irrigation"]):
                return "irrigation_question"
            if any(w in lower for w in ["உரம்", "uram", "urea", "dap", "fertilizer"]):
                return "fertilizer_question"
            return "general_agriculture_question"
        return SEMANTIC_TO_LEGACY_INTENT.get(semantic_intent, "unknown")
