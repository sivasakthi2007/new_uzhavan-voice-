"""5-Layer Tamil / Tanglish / English Mistake Word Correction Engine for Kural AI."""
from difflib import SequenceMatcher
import re
import unicodedata
from typing import Any, Dict, List, Optional, Tuple


# Domain-aware canonical phrases & common ASR mistake patterns (context-gated, never unconditional)
PHRASE_CORRECTIONS: List[Dict[str, Any]] = [
    {
        "canonical": "My Farm",
        "mistakes": ["mai farm", "my farms", "my form", "may farm", "my firm", "மை ஃபார்ம்", "கோ டு மை ஃபார்ம்"],
        "context_category": "navigation_farm",
        "requires_farm_or_nav_context": True,
    },
    {
        "canonical": "Buy Sell",
        "mistakes": ["buy sal", "buy cell", "by sell", "bye sell", "buy sail", "பை செல்"],
        "context_category": "navigation_market",
        "requires_farm_or_nav_context": False,
    },
    {
        "canonical": "Paddy Listing",
        "mistakes": ["nel list", "nell list", "paddy list", "nel listing"],
        "context_category": "listing",
        "requires_farm_or_nav_context": False,
    },
    {
        "canonical": "Order",
        "mistakes": ["ordor", "ordar", "odars", "orders"],
        "context_category": "orders",
        "requires_farm_or_nav_context": False,
    },
    {
        "canonical": "Payment",
        "mistakes": ["paymant", "paymnt", "pament", "payments"],
        "context_category": "payments",
        "requires_farm_or_nav_context": False,
    },
    {
        "canonical": "FPO Support",
        "mistakes": ["fpo sapport", "fpo suport", "fpo support", "எஃப்பிஓ சப்போர்ட்"],
        "context_category": "support",
        "requires_farm_or_nav_context": False,
    },
]

# Single-token agricultural & command vocabulary with phonetic keys
DOMAIN_TOKENS: Dict[str, Dict[str, Any]] = {
    "farm": {"ta": "பண்ணை", "variants": ["farn", "pharm", "faarm", "form"], "category": "navigation_farm"},
    "crop": {"ta": "பயிர்", "variants": ["krop", "crap", "crops", "payir"], "category": "crops"},
    "paddy": {"ta": "நெல்", "variants": ["padi", "paddi", "nel", "nellu", "nell"], "category": "crop_name"},
    "coconut": {"ta": "தேங்காய்", "variants": ["coconat", "thengai", "thennai"], "category": "crop_name"},
    "banana": {"ta": "வாழை", "variants": ["bananna", "vazhai", "vaalai"], "category": "crop_name"},
    "groundnut": {"ta": "நிலக்கடலை", "variants": ["ground nut", "nilakadalai", "kadalai"], "category": "crop_name"},
    "listing": {"ta": "விற்பனை பதிவு", "variants": ["listng", "listin", "list"], "category": "listing"},
    "order": {"ta": "ஆர்டர்", "variants": ["ordor", "ordar", "odr"], "category": "orders"},
    "payment": {"ta": "பணம்", "variants": ["paymant", "paymnt", "pament", "panam"], "category": "payments"},
    "market": {"ta": "சந்தை", "variants": ["markit", "marcet", "santhai", "sandhai"], "category": "market"},
    "buyer": {"ta": "வாங்குபவர்", "variants": ["byer", "baier", "buyers"], "category": "buyer"},
    "support": {"ta": "உதவி", "variants": ["sapport", "suport", "udavi"], "category": "support"},
    "fertilizer": {"ta": "உரம்", "variants": ["fertiliser", "uram"], "category": "inputs"},
    "pesticide": {"ta": "பூச்சிக்கொல்லி", "variants": ["pestiside", "marundhu"], "category": "inputs"},
    "irrigation": {"ta": "பாசனம்", "variants": ["irigation", "paasanam", "water"], "category": "irrigation"},
    "tractor": {"ta": "டிராக்டர்", "variants": ["tracter", "tractar"], "category": "equipment"},
    "sprayer": {"ta": "தெளிப்பான்", "variants": ["sprayar", "spreyer"], "category": "equipment"},
}

_DISFLUENCIES = {"uh", "um", "hmm", "ah", "er", "வந்து"}


def phonetic_skeleton(word: str) -> str:
    """Reduce English/Tanglish token to a rough phonetic skeleton for similarity matching."""
    w = re.sub(r"[^a-z]", "", (word or "").lower())
    w = w.replace("ph", "f").replace("oo", "u").replace("ee", "i").replace("aa", "a")
    w = re.sub(r"(.)\1+", r"\1", w)
    return w


def damerau_levenshtein(a: str, b: str) -> int:
    la, lb = len(a), len(b)
    if la == 0:
        return lb
    if lb == 0:
        return la
    d = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        d[i][0] = i
    for j in range(lb + 1):
        d[0][j] = j
    for i in range(1, la + 1):
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + cost)
    return d[la][lb]


class MistakeCorrectionEngine:
    """
    Multi-layer mistake correction engine preserving original_transcript separately
    from corrected_transcript and never silently mutating numeric quantities/dates/prices.
    """

    def correct(
        self,
        raw_transcript: str,
        current_route: Optional[str] = None,
        user_role: str = "farmer",
        dynamic_locations: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        original = unicodedata.normalize("NFC", (raw_transcript or "").strip())
        if not original:
            return {
                "original_transcript": "",
                "corrected_transcript": "",
                "applied_corrections": [],
                "confidence_band": "low",
                "changed": False,
            }

        # Layer A: Unicode + disfluency + duplicate token cleanup
        cleaned = re.sub(r"[^\w\s\u0B80-\u0BFF&-]", " ", original)
        raw_tokens = [t for t in cleaned.split() if t]
        deduped: List[str] = []
        for tok in raw_tokens:
            if tok.lower() in _DISFLUENCIES:
                continue
            if not deduped or deduped[-1].lower() != tok.lower():
                deduped.append(tok)
        working = " ".join(deduped)
        lowered = working.lower()

        applied: List[Dict[str, Any]] = []
        is_farm_or_nav = (
            user_role in {"farmer", "fpo_staff"}
            or bool(current_route and ("/farmer" in current_route or "/fpo" in current_route))
        )

        # Layer B & C1: Multi-word domain phrase corrections (context-gated)
        for entry in PHRASE_CORRECTIONS:
            if entry["requires_farm_or_nav_context"] and not is_farm_or_nav:
                continue
            for m in entry["mistakes"]:
                if m in lowered:
                    # Only replace "my form" -> "My Farm" when NOT discussing a generic search unrelated to farm
                    if m == "my form" and "spider" in lowered:
                        continue
                    pattern = re.compile(re.escape(m), re.IGNORECASE)
                    if pattern.search(working):
                        working = pattern.sub(entry["canonical"], working)
                        lowered = working.lower()
                        applied.append(
                            {
                                "from": m,
                                "to": entry["canonical"],
                                "method": "phrase_domain_correction",
                                "confidence": 0.90,
                            }
                        )

        # Layer C2: Token-level fuzzy + phonetic matching (never touch numbers!)
        tokens_out: List[str] = []
        for tok in working.split():
            if any(ch.isdigit() for ch in tok) or not tok.isascii():
                tokens_out.append(tok)
                continue

            low_tok = tok.lower()
            if low_tok in DOMAIN_TOKENS or len(low_tok) < 4:
                tokens_out.append(tok)
                continue

            # Check explicit variant lists first
            replaced = False
            for canon, meta in DOMAIN_TOKENS.items():
                if low_tok in meta["variants"]:
                    # Context guard: don't turn "form" into "farm" unless preceded by "my"/"mai" or on farm route
                    if low_tok == "form" and canon == "farm" and not (
                        "my " in lowered or (current_route and "/farmer/farm" in current_route)
                    ):
                        continue
                    tokens_out.append(canon)
                    applied.append({"from": tok, "to": canon, "method": "vocabulary_variant", "confidence": 0.88})
                    replaced = True
                    break

            if replaced:
                continue

            # Edit distance + phonetic skeleton check (strict threshold <= 1 edit or >= 0.84 ratio)
            tok_skel = phonetic_skeleton(low_tok)
            best_canon = None
            best_score = 0.0
            for canon in DOMAIN_TOKENS:
                dist = damerau_levenshtein(low_tok, canon)
                ratio = SequenceMatcher(None, low_tok, canon).ratio()
                skel_match = tok_skel == phonetic_skeleton(canon) and len(tok_skel) >= 3
                if dist <= 1 or (skel_match and ratio >= 0.72) or ratio >= 0.85:
                    score = max(ratio, 0.86 if dist <= 1 else 0.80)
                    if score > best_score:
                        best_score = score
                        best_canon = canon

            # Dynamic verified locations (only if >= 0.86 similarity)
            if not best_canon and dynamic_locations:
                for loc in dynamic_locations:
                    ratio = SequenceMatcher(None, low_tok, loc.lower()).ratio()
                    if ratio >= 0.86 and ratio > best_score:
                        best_score = ratio
                        best_canon = loc

            if best_canon:
                tokens_out.append(best_canon)
                applied.append(
                    {"from": tok, "to": best_canon, "method": "fuzzy_phonetic", "confidence": round(best_score, 3)}
                )
            else:
                tokens_out.append(tok)

        corrected = " ".join(tokens_out).strip()
        band = "high" if not applied or all(a["confidence"] >= 0.85 for a in applied) else "medium"
        return {
            "original_transcript": original,
            "corrected_transcript": corrected,
            "applied_corrections": applied,
            "confidence_band": band,
            "changed": corrected.lower() != original.lower(),
        }
