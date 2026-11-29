"""Confidence-based decision and clarification engine (calibrated engineering layer)."""
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import get_settings
from app.schemas.domain import ExtractedEntities, SemanticIntent


class ConfidenceDecisionEngine:
    """
    Combines semantic similarity, model confidence (when available), ASR agreement,
    entity extraction confidence, conversation consistency, and Farm Memory signals
    into a transparent decision tier (high / medium / low) and single-question clarification plan.
    """

    def evaluate(
        self,
        semantic_intent: SemanticIntent,
        semantic_score: float,
        entities: ExtractedEntities,
        entity_confidence: float,
        questions_asked: List[str],
        expected_field: Optional[str] = None,
        model_confidence: Optional[float] = None,
        asr_agreement: float = 1.0,
        requires_asr_confirmation: bool = False,
        asr_confirmation_prompt: Optional[str] = None,
        farm_memory_context: Optional[Dict[str, Any]] = None,
        has_high_risk_terms: bool = False,
    ) -> Dict[str, Any]:
        settings = get_settings()
        high_thresh = settings.NLP_HIGH_CONFIDENCE_THRESHOLD
        med_thresh = settings.NLP_MEDIUM_CONFIDENCE_THRESHOLD

        # Context & memory consistency signals
        context_consistency = 0.92 if expected_field else 0.78
        open_cases = (farm_memory_context or {}).get("related_open_cases") or []
        memory_match = 0.90 if (semantic_intent == "FOLLOW_UP" and open_cases) else 0.72

        base_intent_signal = semantic_score
        if model_confidence is not None and model_confidence > 0:
            # Blend uncalibrated LLM self-reported confidence with semantic similarity
            base_intent_signal = 0.55 * model_confidence + 0.45 * semantic_score

        combined = (
            0.48 * base_intent_signal
            + 0.18 * entity_confidence
            + 0.14 * asr_agreement
            + 0.12 * context_consistency
            + 0.08 * memory_match
        )
        if requires_asr_confirmation:
            combined = min(combined, 0.58)
        if semantic_intent == "UNKNOWN_INTENT":
            combined = min(combined, 0.45)

        combined = round(max(0.0, min(1.0, combined)), 4)

        if combined >= high_thresh:
            tier = "high"
        elif combined >= med_thresh:
            tier = "medium"
        else:
            tier = "low"

        safety_flags: List[str] = []
        if requires_asr_confirmation:
            safety_flags.append("low_asr_word_confidence")
        if entities.uncertain_entities:
            safety_flags.append("uncertain_agricultural_entity")
        if has_high_risk_terms:
            safety_flags.append("high_risk_chemical_or_dosage_query")
        if entities.urgency_indicators:
            safety_flags.append("farmer_urgency_reported")

        # Determine clarification & next action
        missing, q_field, q_text, next_action, clar_required = self._decide_next_step(
            tier=tier,
            semantic_intent=semantic_intent,
            entities=entities,
            questions_asked=questions_asked,
            expected_field=expected_field,
            requires_asr_confirmation=requires_asr_confirmation,
            asr_confirmation_prompt=asr_confirmation_prompt,
            open_cases=open_cases,
            safety_flags=safety_flags,
        )

        if tier != "high" or missing or has_high_risk_terms or semantic_intent in {"CROP_HEALTH_ISSUE", "EXPERT_SUPPORT"}:
            if "requires_expert_verification" not in safety_flags and semantic_intent in {
                "CROP_HEALTH_ISSUE",
                "EXPERT_SUPPORT",
            }:
                safety_flags.append("requires_expert_verification")

        return {
            "intent_confidence": combined,
            "decision_tier": tier,
            "missing_information": missing,
            "clarification_required": clar_required,
            "clarification_field": q_field,
            "clarification_question": q_text,
            "next_action": next_action,
            "safety_flags": safety_flags,
            "confidence_breakdown": {
                "semantic_similarity": semantic_score,
                "model_confidence": model_confidence,
                "entity_confidence": entity_confidence,
                "asr_agreement": asr_agreement,
                "context_consistency": context_consistency,
                "memory_match": memory_match,
                "thresholds": {"high": high_thresh, "medium": med_thresh},
            },
        }

    def _decide_next_step(
        self,
        tier: str,
        semantic_intent: SemanticIntent,
        entities: ExtractedEntities,
        questions_asked: List[str],
        expected_field: Optional[str],
        requires_asr_confirmation: bool,
        asr_confirmation_prompt: Optional[str],
        open_cases: List[Dict[str, Any]],
        safety_flags: List[str],
    ) -> Tuple[List[str], Optional[str], Optional[str], str, bool]:
        asked = set(questions_asked)

        # 1. ASR low word confidence or uncertain word -> never silently guess; ask confirmation
        if requires_asr_confirmation and asr_confirmation_prompt:
            return ["asr_confirmation"], "asr_confirmation", asr_confirmation_prompt, "ask_clarification", True

        # 2. Uncertain extracted entity -> confirm explicitly
        if "crop_name" in entities.uncertain_entities:
            cand = entities.uncertain_entities["crop_name"]["candidate"]
            return (
                ["crop_name"],
                "crop_name",
                f"நீங்கள் '{cand}' பயிரைப் பற்றிச் சொல்கிறீர்களா? தயவுசெய்து பயிர் பெயரை உறுதிப்படுத்தவும்.",
                "ask_clarification",
                True,
            )

        # 3. Greeting
        if semantic_intent == "GENERAL_GREETING":
            return [], None, None, "greet_and_listen", False

        # 4. Follow-up referencing previous cases ("நேத்து சொன்ன பிரச்சினை இன்னும் இருக்கு")
        if semantic_intent == "FOLLOW_UP" and not expected_field:
            if len(open_cases) > 1 and "case_selection" not in asked:
                case_list = ", ".join(f"{c['case_code']} ({c['crop_name']})" for c in open_cases[:3])
                return (
                    ["case_selection"],
                    "case_selection",
                    f"உங்களுக்கு ஒன்றுக்கு மேற்பட்ட வழக்குகள் உள்ளன ({case_list}). இதில் எதைப் பற்றித் தொடர வேண்டும்?",
                    "ask_clarification",
                    True,
                )
            return [], None, None, "retrieve_case_status", False

        # 5. Low confidence (<0.55) -> do not guess; ask farmer to rephrase with simple example
        if tier == "low" or semantic_intent == "UNKNOWN_INTENT":
            safety_flags.append("low_confidence_no_guess")
            return (
                ["clarify_intent"],
                "clarify_intent",
                "மன்னிக்கவும், நீங்கள் சொன்னதைத் தெளிவாகப் புரிந்துகொள்ள முடியவில்லை. "
                "எ.கா: 'என் நெல் பயிர் இலை மஞ்சளாக மாறுகிறது' அல்லது 'நெல் சந்தை விலை என்ன?' என்று மீண்டும் சொல்ல முடியுமா?",
                "ask_clarification",
                True,
            )

        # 6. Crop health & follow-up slot checking (one question at a time, never repeat asked fields)
        missing: List[str] = []
        if semantic_intent in {"CROP_HEALTH_ISSUE", "FOLLOW_UP", "FARM_ADVISORY"}:
            if not entities.crop_name:
                missing.append("crop_name")
            if semantic_intent in {"CROP_HEALTH_ISSUE", "FOLLOW_UP"} and not entities.reported_symptoms:
                missing.append("reported_symptoms")
            if semantic_intent in {"CROP_HEALTH_ISSUE", "FOLLOW_UP"} and not (entities.crop_age or entities.symptom_duration):
                missing.append("crop_age")
            if semantic_intent in {"CROP_HEALTH_ISSUE", "FOLLOW_UP"} and not entities.symptom_distribution:
                missing.append("symptom_distribution")

        # Medium confidence (0.55-0.79): present likely interpretation in simple Tamil + ask confirmation/missing slot
        if tier == "medium" and not expected_field:
            if semantic_intent == "CROP_HEALTH_ISSUE" and not entities.crop_name:
                return (
                    missing,
                    "crop_name",
                    "நீங்கள் பயிரில் ஏற்பட்டுள்ள பிரச்சனையைப் பற்றிச் சொல்கிறீர்களா? எந்தப் பயிரில் இந்தப் பிரச்சினை இருக்கிறது?",
                    "ask_clarification",
                    True,
                )
            if semantic_intent == "CROP_HEALTH_ISSUE" and not entities.reported_symptoms:
                return (
                    missing,
                    "reported_symptoms",
                    "இலை மஞ்சளாகிறதா அல்லது காய்ந்து போகிறதா? என்ன அறிகுறி தெரிகிறது?",
                    "ask_clarification",
                    True,
                )

        question_bank = {
            "crop_name": "எந்தப் பயிரில் இந்தப் பிரச்சினை இருக்கிறது?",
            "reported_symptoms": "இலை மஞ்சளாகிறதா அல்லது காய்ந்து போகிறதா? என்ன அறிகுறி தெரிகிறது?",
            "crop_age": "பயிர் நடவு செய்து எத்தனை நாட்கள் ஆகிறது (அல்லது எத்தனை நாளாக இப்படியிருக்கு)?",
            "symptom_distribution": "இந்த அறிகுறி எல்லா செடிகளிலும் இருக்கிறதா அல்லது சில செடிகளில் மட்டும் இருக்கிறதா?",
        }

        for field in missing:
            if field not in asked and field in question_bank:
                return missing, field, question_bank[field], "ask_clarification", True

        if semantic_intent in {"ORDER_STATUS", "PAYMENT_STATUS"}:
            return missing, None, None, "retrieve_case_status", False

        return missing, None, None, "provide_guidance", False
