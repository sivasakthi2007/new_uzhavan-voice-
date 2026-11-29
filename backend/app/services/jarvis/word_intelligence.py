"""Word-to-Action Intelligence Engine: Single-Word, Multiword & Conversational Resolution."""
import threading
from typing import Any, Dict, List, Optional


_UNKNOWN_LOCK = threading.Lock()
_ANONYMIZED_UNKNOWN_TERMS: List[Dict[str, Any]] = []


WORD_INTELLIGENCE_MAP: Dict[str, Dict[str, Any]] = {
    "payment": {
        "canonical_term": "Payment",
        "related_words": ["paid", "pending", "settlement", "transaction", "due", "balance", "upi", "bank"],
        "synonyms": ["payout", "remittance", "kattanam", "panam"],
        "ta": ["பணம்", "கட்டணம்", "நிலுவை", "பணம் வரவு"],
        "tanglish": ["panam", "kattanam", "payment varala", "pending evlo"],
        "en": ["payment", "payments", "pending payment", "payment status", "transactions", "settlement"],
        "common_errors": ["paymant", "paymnt", "pament", "பேமென்ட்", "பேமெண்ட்"],
        "phonetic_variants": ["paymant", "pament"],
        "related_topics": ["order", "farmer_settlement", "payment_reminder"],
        "possible_intents": ["GET_PAYMENTS", "GET_PENDING_PAYMENTS", "GET_PAID_PAYMENTS", "GET_TRANSACTIONS"],
        "contextual_questions": {
            "ta": "பணம் குறித்து என்ன தெரிந்து கொள்ள வேண்டும்? நிலுவை (Pending), பெற்றது (Paid), அல்லது பரிவர்த்தனை வரலாறு?",
            "en": "What would you like to check about payments — Pending amount, Paid amount, or Transaction history?",
        },
        "answer_sources": ["payments", "payment_transactions", "farmer_settlements"],
        "valid_destinations": ["/farmer/payments", "/fpo/payments"],
        "supported_actions": ["explain_payment_status", "list_pending_payments", "list_transactions", "navigate"],
        "allowed_roles": ("farmer", "fpo_staff", "buyer", "admin"),
    },
    "order": {
        "canonical_term": "Order",
        "related_words": ["delivery", "pickup", "dispatch", "status", "tracking", "cancel", "quantity"],
        "synonyms": ["purchase", "shipment"],
        "ta": ["ஆர்டர்", "ஆர்டர்கள்", "டெலிவரி"],
        "tanglish": ["order enga irukku", "order vandhucha", "first order"],
        "en": ["order", "orders", "order status", "order tracking", "my orders"],
        "common_errors": ["ordor", "ordar", "odars", "ஆர்டர் ஸ்டேட்டஸ்"],
        "phonetic_variants": ["ordor", "ordar"],
        "related_topics": ["logistics", "payment", "prebooking"],
        "possible_intents": ["GET_ORDERS", "GET_ORDER_STATUS", "CANCEL_ORDER_REQUEST"],
        "contextual_questions": {
            "ta": "உங்கள் ஆர்டர்கள் குறித்து என்ன பார்க்க வேண்டும்? சமீபத்திய ஆர்டர் நிலை, டெலிவரி அல்லது கட்டண விவரம்?",
            "en": "What would you like to know about your orders — latest order status, delivery tracking, or payment?",
        },
        "answer_sources": ["orders", "logistics_updates", "transport_jobs"],
        "valid_destinations": ["/farmer/orders", "/fpo/orders"],
        "supported_actions": ["list_orders", "get_order_status", "request_cancellation", "navigate"],
        "allowed_roles": ("farmer", "fpo_staff", "buyer", "transporter", "admin"),
    },
    "farm": {
        "canonical_term": "Farm",
        "related_words": ["land", "acres", "soil", "irrigation", "village", "district", "resource"],
        "synonyms": ["nilam", "pannai", "farmland"],
        "ta": ["நிலம்", "என் நிலம்", "பண்ணை", "விவசாய நிலம்"],
        "tanglish": ["my farm", "en nilam", "vivasaya nilam", "pannai"],
        "en": ["farm", "my farm", "farms", "farm details", "farm resource"],
        "common_errors": ["mai farm", "my form", "farn", "மை ஃபார்ம்"],
        "phonetic_variants": ["farn", "pharm"],
        "related_topics": ["crop", "harvest", "farm_memory"],
        "possible_intents": ["GET_FARM_DETAILS", "NAVIGATE_MY_FARM"],
        "contextual_questions": {
            "ta": "பண்ணை விவரங்கள், பயிர்கள், அல்லது பண்ணை வளங்கள் எதைப் பார்க்க வேண்டும்?",
            "en": "Would you like to view your farm details, crop records, or farm resources?",
        },
        "answer_sources": ["farms", "farm_resources"],
        "valid_destinations": ["/farmer/farm", "/fpo/farmers"],
        "supported_actions": ["get_farm_details", "navigate"],
        "allowed_roles": ("farmer", "fpo_staff", "expert", "admin"),
    },
    "crop": {
        "canonical_term": "Crop",
        "related_words": ["paddy", "coconut", "banana", "groundnut", "variety", "stage", "sowing", "disease"],
        "synonyms": ["payir", "plantation", "produce"],
        "ta": ["பயிர்", "பயிர்கள்", "நெல்", "தேங்காய்", "வாழை"],
        "tanglish": ["payir", "en crop", "nel", "paddy"],
        "en": ["crop", "crops", "crop details", "crop stage", "crop ledger"],
        "common_errors": ["krop", "crap"],
        "phonetic_variants": ["krop"],
        "related_topics": ["farm", "harvest", "support_case"],
        "possible_intents": ["GET_CROP_DETAILS", "CROP_ADVISORY"],
        "contextual_questions": {
            "ta": "உங்கள் பயிர் நிலை விவரம் பார்க்க வேண்டுமா, அல்லது பயிர் நோய்/ஆலோசனை கேட்க வேண்டுமா?",
            "en": "Do you want to view your crop records or ask for crop health advice?",
        },
        "answer_sources": ["crops", "crop_ledger_entries"],
        "valid_destinations": ["/farmer/farm?tab=crops", "/farmer/voice"],
        "supported_actions": ["get_crop_records", "crop_advisory", "navigate"],
        "allowed_roles": ("farmer", "fpo_staff", "expert", "admin"),
    },
    "harvest_listing": {
        "canonical_term": "Harvest Listing",
        "related_words": ["sell", "available", "moottai", "kg", "expected price", "harvest record"],
        "synonyms": ["produce listing", "sale listing"],
        "ta": ["விற்பனை பதிவு", "அறுவடை", "அறுவடைப் பதிவு"],
        "tanglish": ["listing podu", "nel vikka", "sell pannanum", "harvest"],
        "en": ["listing", "harvest listing", "harvest", "sell produce", "harvest record"],
        "common_errors": ["nel list", "listng", "buy sal"],
        "phonetic_variants": ["listin"],
        "related_topics": ["prebooking", "buyer_requirement", "market_price"],
        "possible_intents": ["CREATE_HARVEST_LISTING", "SEARCH_HARVEST_LISTINGS"],
        "contextual_questions": {
            "ta": "புதிய விற்பனைப் பதிவு உருவாக்க வேண்டுமா, அல்லது உங்கள் முந்தைய பதிவுகளின் நிலையைப் பார்க்க வேண்டுமா?",
            "en": "Would you like to create a new harvest listing or check your existing listings?",
        },
        "answer_sources": ["harvest_listings", "harvest_records"],
        "valid_destinations": ["/farmer/market?tab=available", "/farmer/farm?tab=harvests"],
        "supported_actions": ["create_harvest_listing", "search_harvest_listings", "navigate"],
        "allowed_roles": ("farmer", "fpo_staff", "buyer", "admin"),
    },
    "buyer_requirement": {
        "canonical_term": "Buyer Requirement",
        "related_words": ["buyer", "demand", "offer price", "aggregation", "prebooking", "negotiation"],
        "synonyms": ["buyer need", "market demand"],
        "ta": ["வாங்குபவர் தேவை", "வாங்குபவர்", "கூட்டு விற்பனை"],
        "tanglish": ["buyer requirement", "vaangubavar thevai", "aggregation"],
        "en": ["buyer", "buyer requirement", "buyer needs", "aggregation", "prebooking", "offer"],
        "common_errors": ["byer", "requirments"],
        "phonetic_variants": ["baier"],
        "related_topics": ["harvest_listing", "market_price"],
        "possible_intents": ["NAVIGATE_BUYER_REQUIREMENTS", "NAVIGATE_PREBOOKINGS"],
        "contextual_questions": {
            "ta": "திறந்த வாங்குபவர் தேவைகளைப் பார்க்க வேண்டுமா, அல்லது முன்பதிவு (Pre-Booking) நிலை பார்க்க வேண்டுமா?",
            "en": "Would you like to view open buyer requirements or your pre-bookings?",
        },
        "answer_sources": ["buyer_requirements", "pre_order_bookings", "aggregation_groups", "negotiation_offers"],
        "valid_destinations": ["/farmer/market?tab=requirements", "/farmer/market?tab=preorders", "/buyer/portal"],
        "supported_actions": ["search_buyer_requirements", "get_prebookings", "navigate"],
        "allowed_roles": ("farmer", "fpo_staff", "buyer", "admin"),
    },
    "logistics": {
        "canonical_term": "Logistics",
        "related_words": ["transport", "vehicle", "pickup", "driver", "transporter", "delivery"],
        "synonyms": ["shipping", "transport job"],
        "ta": ["போக்குவரத்து", "வாகனம்", "டிராக்டர்"],
        "tanglish": ["transport", "vehicle", "pickup", "logistics"],
        "en": ["logistics", "transport", "transporter", "vehicle", "pickup", "delivery"],
        "common_errors": ["logistcs", "trnsport"],
        "phonetic_variants": ["trnsport"],
        "related_topics": ["order", "local_contacts"],
        "possible_intents": ["GET_ORDERS", "NAVIGATE_TRANSPORTER_PORTAL"],
        "contextual_questions": {
            "ta": "ஆர்டர் போக்குவரத்து நிலையைப் பார்க்க வேண்டுமா, அல்லது உள்ளூர் டிராக்டர்/வாகனத் தொடர்பைப் பார்க்க வேண்டுமா?",
            "en": "Do you want to check order transport status or local tractor/transport contacts?",
        },
        "answer_sources": ["logistics_updates", "transport_jobs", "vehicles", "transporters"],
        "valid_destinations": ["/farmer/orders", "/transporter/jobs", "/farmer/support"],
        "supported_actions": ["get_order_status", "navigate"],
        "allowed_roles": ("farmer", "fpo_staff", "transporter", "admin"),
    },
    "support": {
        "canonical_term": "Support",
        "related_words": ["fpo", "officer", "expert", "callback", "missed call", "ivr", "sms", "case", "feedback"],
        "synonyms": ["help", "udavi", "assistance"],
        "ta": ["உதவி", "தொடர்பு", "நிபுணர் உதவி", "திரும்ப அழைப்பு"],
        "tanglish": ["support", "fpo help", "callback", "expert", "udavi"],
        "en": ["support", "fpo support", "expert support", "callback", "case", "ivr", "sms", "local support"],
        "common_errors": ["sapport", "suport", "எஃப்பிஓ சப்போர்ட்"],
        "phonetic_variants": ["saport"],
        "related_topics": ["crop", "farm_memory"],
        "possible_intents": ["OPEN_FPO_SUPPORT", "CREATE_SUPPORT_REQUEST", "REQUEST_FPO_CALLBACK"],
        "contextual_questions": {
            "ta": "FPO அதிகாரியின் திரும்ப அழைப்பு (Callback) கோர வேண்டுமா, அல்லது புதிய உதவி வழக்கு பதிவு செய்ய வேண்டுமா?",
            "en": "Would you like to request an FPO callback, create a support case, or open support contacts?",
        },
        "answer_sources": ["support_cases", "case_updates", "fpo_officers", "local_support_contacts", "callback_requests", "ivr_call_sessions", "sms_message_logs"],
        "valid_destinations": ["/farmer/support", "/fpo/cases", "/fpo/communications"],
        "supported_actions": ["request_fpo_callback", "create_support_request", "navigate"],
        "allowed_roles": ("farmer", "fpo_staff", "expert", "admin"),
    },
}


def record_unknown_term(term: str, route: Optional[str] = None, role: str = "farmer") -> None:
    """Record anonymized recognition/vocabulary gap without storing user identity or raw audio."""
    clean = (term or "").strip()
    if not clean or len(clean) > 120:
        return
    with _UNKNOWN_LOCK:
        _ANONYMIZED_UNKNOWN_TERMS.append({"term": clean, "route": route, "role": role})
        if len(_ANONYMIZED_UNKNOWN_TERMS) > 200:
            del _ANONYMIZED_UNKNOWN_TERMS[0]


def get_unknown_terms() -> List[Dict[str, Any]]:
    with _UNKNOWN_LOCK:
        return list(_ANONYMIZED_UNKNOWN_TERMS)


class WordIntelligenceEngine:
    """Resolves single-word topics, multiword intents, and conversational questions."""

    def detect_topic(self, text: str) -> Optional[Dict[str, Any]]:
        lowered = (text or "").lower().strip(" .,?!")
        if not lowered:
            return None
        tokens = lowered.split()
        if len(tokens) > 2:
            return None

        for key, entry in WORD_INTELLIGENCE_MAP.items():
            candidates = (
                [entry["canonical_term"].lower()]
                + [x.lower() for x in entry["en"]]
                + [x.lower() for x in entry["ta"]]
                + [x.lower() for x in entry["tanglish"]]
                + [x.lower() for x in entry["synonyms"]]
                + [x.lower() for x in entry["common_errors"]]
            )
            if lowered in candidates or (len(tokens) == 1 and tokens[0] in candidates):
                return {"topic_key": key, "entry": entry}
        return None
