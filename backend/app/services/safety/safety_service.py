"""Agricultural safety and structured response guardrails."""
import re
from typing import List

from app.schemas.domain import KnowledgeCitation, NLPAnalysisResult, SafetyStructuredResponse


HIGH_RISK_PATTERNS = [
    r"\b(dose|dosage|ml|litre|liter|gram|mix|spray|pesticide|fungicide|insecticide|chemical|poison)\b",
    r"(மருந்து அளவு|எவ்வளவு தெளிக்க|கலக்க|விஷம்|பூச்சிக்கொல்லி அளவு)",
]


def is_high_risk_query(text: str) -> bool:
    lowered = text.lower()
    return any(re.search(pat, lowered) for pat in HIGH_RISK_PATTERNS)


def build_safety_response(
    nlp: NLPAnalysisResult,
    citations: List[KnowledgeCitation],
    expert_confirmed_note: str | None = None,
) -> SafetyStructuredResponse:
    """
    Separate farmer-reported symptoms, possible explanations, verified guidance,
    and expert-confirmed advice. Never fabricates chemical dosages or diagnoses.
    """
    symptoms = list(nlp.entities.reported_symptoms or [])
    if not symptoms and nlp.intent in {"crop_problem", "pest_problem", "disease_symptoms"}:
        symptoms = [nlp.normalized_message]

    possible_explanations: List[str] = []
    crop = (nlp.entities.crop_name or "").lower()
    symptom_blob = " ".join(symptoms).lower() + " " + nlp.normalized_message.lower()

    if "yellow" in symptom_blob or "மஞ்சள்" in symptom_blob:
        possible_explanations.append(
            "Possible causes include nitrogen or zinc/iron nutrient imbalance, root waterlogging, or early sucking-pest/stem-borer stress (not a confirmed diagnosis)."
        )
    if "spot" in symptom_blob or "புள்ளி" in symptom_blob or "blight" in symptom_blob:
        possible_explanations.append(
            "Leaf spots may indicate fungal or bacterial foliar infection favored by humidity or crowding; visual inspection by an expert is recommended."
        )
    if "curl" in symptom_blob or "சுருட்டு" in symptom_blob:
        possible_explanations.append(
            "Leaf curling can result from sap-sucking vectors (whiteflies/thrips/aphids) or viral stress."
        )
    if "borer" in symptom_blob or "புழு" in symptom_blob or "worm" in symptom_blob:
        possible_explanations.append(
            "Reported caterpillar/borer signs suggest checking stem bases or bolls for pest threshold levels."
        )
    if not possible_explanations and nlp.intent in {"crop_problem", "pest_problem", "disease_symptoms"}:
        possible_explanations.append(
            f"Reported observations on {crop or 'the crop'} require field-context verification before confirming cause."
        )

    verified_guidance: List[str] = []
    if citations:
        for cit in citations:
            verified_guidance.append(
                f"[{cit.issuing_organization} — {cit.title}]: {cit.excerpt}"
            )
    else:
        verified_guidance.append(
            "No sufficiently matching verified TNAU/ICAR advisory was found for these exact details. Please share additional field details or escalate to an FPO agricultural expert."
        )

    high_risk = is_high_risk_query(nlp.original_message) or nlp.requires_expert or len(citations) == 0

    return SafetyStructuredResponse(
        farmer_reported_symptoms=symptoms,
        possible_explanations=possible_explanations,
        verified_guidance=verified_guidance,
        expert_confirmed_advice=expert_confirmed_note
        or "Pending agricultural expert review. Exact pesticide/fertilizer dosage requires verified expert confirmation.",
        safety_disclaimer=(
            "UZHAVAN360 distinguishes farmer-reported symptoms from verified TNAU/ICAR extension guidance. "
            "Chemical dosages and mixing instructions are never auto-generated without expert confirmation."
        ),
        requires_expert=high_risk,
    )
