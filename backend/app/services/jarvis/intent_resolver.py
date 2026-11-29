"""Hybrid Smart Intent Recognition Engine (Exact + Alias + Fuzzy + Semantic + Context + Confidence)."""
from difflib import SequenceMatcher
import re
from typing import Any, Dict, List, Optional, Tuple

from app.services.jarvis.command_registry import get_cached_command_registry


_STT_TYPO_MAP = {
    "mai": "my",
    "ordar": "order",
    "odars": "orders",
    "paymant": "payment",
    "paymnt": "payment",
    "vikka": "sell",
    "podu": "create",
    "vandhucha": "status",
    "irukku": "status",
    "evlo": "pending",
    "sandhai": "santhai",
    "nellu": "nel",
    "nell": "nel",
    "reqirements": "requirements",
    "requirments": "requirements",
    "prebook": "prebooking",
}

_FILLER_PATTERNS = [
    r"\bopen pannu\b",
    r"\bopen\b",
    r"\bpannu\b",
    r"\bpannunga\b",
    r"\bkaattu\b",
    r"\bkaattunga\b",
    r"\bsollu\b",
    r"\bsollunga\b",
    r"\bcheck\b",
    r"\bshow\b",
    r"\bplease\b",
    r"\bgo to\b",
    r"-ku po\b",
    r"\bku po\b",
    r"\bpo\b",
    r"\benna\b",
    r"\benga\b",
    r"\bdetails\b",
]


def normalize_utterance(raw_text: str) -> Tuple[str, str]:
    """
    Normalize Tamil/Tanglish/English speech text:
    - lowercase, collapse punctuation/spaces, deduplicate consecutive repeated words
    - apply common STT/transliteration fixes
    Returns (full_normalized, core_phrase_without_fillers).
    """
    cleaned = re.sub(r"[^\w\s\u0B80-\u0BFF&-]", " ", (raw_text or "").lower())
    tokens = [t for t in cleaned.split() if t]

    # Deduplicate consecutive repeated words ("my my farm" -> "my farm")
    deduped: List[str] = []
    for tok in tokens:
        mapped = _STT_TYPO_MAP.get(tok, tok)
        if not deduped or deduped[-1] != mapped:
            deduped.append(mapped)

    full_norm = " ".join(deduped)
    core = full_norm
    for pat in _FILLER_PATTERNS:
        core = re.sub(pat, " ", core)
    core = re.sub(r"\s+", " ", core).strip()
    return full_norm, (core or full_norm)


def _fuzzy_ratio(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def resolve_smart_intent(
    raw_text: str,
    user_role: str,
    current_route: Optional[str] = None,
    asr_confidence: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Hybrid 5-stage intent resolver:
    1. Predefined Command Registry exact/alias match
    2. Fuzzy string matching (with semantic & role gating)
    3. Semantic keyword overlap
    4. Context-aware adjustment (current route & role)
    5. Confidence-based decision policy (heuristic score, not calibrated probability)
    """
    full_norm, core = normalize_utterance(raw_text)
    registry = get_cached_command_registry()

    scored: List[Dict[str, Any]] = []
    for entry in registry:
        role_ok = user_role in entry["roles"]
        aliases = [a.lower() for a in entry["aliases"]]
        sem_kw = [k.lower() for k in entry["semantic_keywords"]]

        best_score = 0.0
        match_method = "none"

        # Stage 1: Exact or strong alias substring match
        for alias in aliases:
            if core == alias or full_norm == alias:
                best_score = max(best_score, 0.97)
                match_method = "exact_alias"
            elif alias in full_norm or alias in core:
                # Longer alias substring match gets higher score
                coverage = len(alias) / max(len(core), len(alias), 1)
                score = 0.88 + min(0.08, coverage * 0.08)
                if score > best_score:
                    best_score = score
                    match_method = "alias_substring"

        # Stage 2: Fuzzy matching against aliases (gated by semantic keyword or high similarity)
        if best_score < 0.88:
            for alias in aliases:
                r_core = _fuzzy_ratio(core, alias)
                r_full = _fuzzy_ratio(full_norm, alias)
                r = max(r_core, r_full)
                # Token-level fuzzy check ("ordar status" vs "order status")
                core_tokens = set(core.split())
                sem_hit = any(
                    kw in core_tokens or any(_fuzzy_ratio(ct, kw) >= 0.78 for ct in core_tokens)
                    for kw in sem_kw
                )
                if r >= 0.76 or (r >= 0.62 and sem_hit):
                    f_score = min(0.89, r * (1.03 if sem_hit else 0.95))
                    if f_score > best_score:
                        best_score = f_score
                        match_method = "fuzzy_semantic" if sem_hit else "fuzzy_alias"

        # Stage 3: Semantic keyword overlap
        if best_score < 0.80:
            tokens = set(full_norm.split())
            hits = sum(
                1
                for kw in sem_kw
                if kw in tokens or any(_fuzzy_ratio(t, kw) >= 0.80 for t in tokens)
            )
            if hits > 0:
                sem_score = min(0.86, 0.56 + hits * 0.14)
                if sem_score > best_score:
                    best_score = sem_score
                    match_method = "semantic_keywords"

        # Stage 4: Context boost / penalty
        if current_route and entry["destination_key"] in (current_route or ""):
            best_score = min(0.98, best_score + 0.02)

        # Penalize unauthorized roles slightly in ranking so authorized routes win ties
        rank_score = best_score if role_ok else best_score * 0.85

        if best_score > 0.40:
            scored.append(
                {
                    "entry": entry,
                    "score": round(best_score, 4),
                    "rank_score": round(rank_score, 4),
                    "role_authorized": role_ok,
                    "method": match_method,
                }
            )

    scored.sort(key=lambda x: x["rank_score"], reverse=True)

    if not scored:
        return {
            "matched": False,
            "intent": None,
            "confidence": 0.0,
            "decision": "repeat",
            "method": "none",
            "normalized_text": full_norm,
            "core_phrase": core,
            "ambiguous": False,
        }

    top = scored[0]
    second = scored[1] if len(scored) > 1 else None
    final_conf = top["score"]
    if asr_confidence is not None:
        final_conf = round(min(final_conf, (final_conf * 0.7) + (asr_confidence * 0.3)), 4)

    ambiguous = bool(
        second
        and second["role_authorized"] == top["role_authorized"]
        and abs(top["score"] - second["score"]) < 0.05
        and final_conf < 0.90
    )

    if ambiguous:
        decision = "clarify"
    elif final_conf >= 0.90:
        decision = "execute_direct"
    elif final_conf >= 0.75:
        decision = "execute_unambiguous"
    elif final_conf >= 0.50:
        decision = "clarify"
    else:
        decision = "repeat"

    return {
        "matched": True,
        "intent": top["entry"]["intent"],
        "entry": top["entry"],
        "confidence": final_conf,
        "decision": decision,
        "method": top["method"],
        "role_authorized": top["role_authorized"],
        "normalized_text": full_norm,
        "core_phrase": core,
        "ambiguous": ambiguous,
        "alternate": second["entry"] if ambiguous and second else None,
    }
