"""Configurable NLP provider orchestrating Speech Processing, Normalization, Semantic/LLM Intent, Entity Extraction, and Confidence Decision."""
import json
import logging
import re
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import get_settings
from app.schemas.domain import ExtractedEntities, NLPAnalysisResult, SemanticIntent
from app.services.nlp.confidence_engine import ConfidenceDecisionEngine
from app.services.nlp.entity_extractor import AgriculturalEntityExtractor
from app.services.nlp.normalizer import TamilTanglishNormalizer
from app.services.nlp.semantic_matcher import (
    LEGACY_TO_SEMANTIC_INTENT,
    SemanticIntentMatcher,
)
from app.services.safety.safety_service import is_high_risk_query
from app.services.voice.speech_processor import SpeechRecognitionProcessor


logger = logging.getLogger("uzhavan360.nlp")

SYSTEM_PROMPT = """You are the UZHAVAN360 Tamil-first agricultural NLP analyzer.
Understand Standard Tamil, colloquial Tamil, regional dialects, Tamil-English code-mixing, Tanglish, spelling variations, and ASR errors.
Return ONLY valid JSON with these exact keys:
{
  "semantic_intent": one of ["CROP_HEALTH_ISSUE","CROP_INFORMATION","FARM_ADVISORY","WEATHER_QUERY","MARKET_PRICE_QUERY","BUYER_REQUIREMENT","SELL_PRODUCE","HARVEST_UPDATE","FARMER_REGISTRATION","EXPERT_SUPPORT","ORDER_STATUS","PAYMENT_STATUS","LOGISTICS_SUPPORT","FOLLOW_UP","GENERAL_GREETING","UNKNOWN_INTENT"],
  "intent_confidence": float between 0 and 1,
  "language": "ta" | "tanglish" | "tamil_english_mixed" | "en",
  "original_transcript": string,
  "corrected_transcript": string or null,
  "normalized_meaning": string (clear Tamil interpretation),
  "entities": {
    "crop_name": string or null,
    "crop_variety": string or null,
    "crop_age": string or null,
    "growth_stage": string or null,
    "village": string or null,
    "district": string or null,
    "land_area": string or null,
    "sowing_date": string or null,
    "expected_harvest_date": string or null,
    "reported_symptoms": array of strings,
    "affected_plant_parts": array of strings,
    "symptom_distribution": string or null,
    "symptom_duration": string or null,
    "water_condition": string or null,
    "irrigation_info": string or null,
    "soil_info": string or null,
    "pest_observation": string or null,
    "previous_treatment": string or null,
    "fertilizer_used": string or null,
    "pesticide_used": string or null,
    "urgency_indicators": array of strings,
    "uncertain_entities": object
  },
  "missing_information": array of missing field names,
  "clarification_required": boolean,
  "clarification_field": string or null,
  "clarification_question": single concise Tamil question or null,
  "safety_flags": array of strings
}
Rules:
- Never fabricate missing values; use null if unknown.
- Never silently replace uncertain words with guessed agricultural terms.
- Ask at most ONE concise Tamil clarification question and never repeat already-asked fields.
- Never invent pesticide names or chemical dosages.
"""


def _extract_json_block(raw_text: str) -> str:
    cleaned = raw_text.strip()
    cleaned = re.sub(r"<think>.*?</think>", "", cleaned, flags=re.DOTALL).strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL)
    if fence:
        return fence.group(1)
    brace = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if brace:
        return brace.group(0)
    return cleaned


class NLPProviderService:
    """Routes NLP analysis through modular speech/normalization/semantic/confidence pipeline or live Qwen3-8B."""

    def __init__(self) -> None:
        self.speech_processor = SpeechRecognitionProcessor()
        self.normalizer = TamilTanglishNormalizer()
        self.entity_extractor = AgriculturalEntityExtractor()
        self.semantic_matcher = SemanticIntentMatcher()
        self.confidence_engine = ConfidenceDecisionEngine()

    def analyze(
        self,
        message: str,
        expected_field: Optional[str] = None,
        known_entities: Optional[Dict[str, Any]] = None,
        questions_asked: Optional[List[str]] = None,
        farm_context: Optional[Dict[str, Any]] = None,
        asr_result: Optional[Dict[str, Any]] = None,
        allow_remote_microservice: bool = True,
    ) -> NLPAnalysisResult:
        settings = get_settings()
        asked = list(questions_asked or [])

        # 1. Optional separate NLP microservice forwarding
        if allow_remote_microservice and settings.NLP_SERVICE_URL.strip():
            try:
                resp = httpx.post(
                    f"{settings.NLP_SERVICE_URL.rstrip('/')}/analyze",
                    json={
                        "message": message,
                        "expected_field": expected_field,
                        "known_entities": known_entities,
                        "questions_asked": asked,
                        "farm_context": farm_context or {},
                    },
                    timeout=settings.NLP_TIMEOUT_SECONDS,
                )
                resp.raise_for_status()
                return NLPAnalysisResult.model_validate(resp.json())
            except Exception as exc:
                logger.warning("Standalone NLP service unreachable (%s); using direct provider/pipeline.", type(exc).__name__)

        # 2. Speech Recognition Post-Processing (gracefully supports single transcript or N-best + confidences)
        speech_info = self.speech_processor.process(
            transcript=message,
            hypotheses=(asr_result or {}).get("hypotheses"),
            word_confidences=(asr_result or {}).get("word_confidences"),
            detected_language=(asr_result or {}).get("detected_language"),
        )

        # 3. Tamil / Tanglish Normalization (preserving original_transcript)
        norm_info = self.normalizer.normalize(speech_info.original_transcript)

        # 4. Agricultural Entity Extraction
        entities, entity_conf = self.entity_extractor.extract(
            original_text=speech_info.original_transcript,
            normalized_meaning=norm_info.normalized_meaning,
            expected_field=expected_field,
            known_entities=known_entities,
            uncertain_words=speech_info.uncertain_words,
        )

        # 5. Semantic Similarity Intent Scoring
        semantic_intent, semantic_score, _all_scores = self.semantic_matcher.score_intents(
            original_text=speech_info.original_transcript,
            normalized_meaning=norm_info.normalized_meaning,
            entities=entities,
            expected_field=expected_field,
        )

        model_confidence: Optional[float] = None
        provider_mode = "demo_rule_fallback"
        model_name = "local-tamil-semantic-fallback"
        provider_notice = (
            "Demo semantic & Tamil/Tanglish fallback active (Qwen/Qwen3-8B external endpoint not configured)."
        )
        corrected_transcript: Optional[str] = None

        # 6. Optional Live Qwen/Qwen3-8B OpenAI-Compatible Endpoint
        if settings.is_live_nlp_configured:
            try:
                llm_out = self._call_openai_compatible(
                    message=speech_info.original_transcript,
                    normalized_meaning=norm_info.normalized_meaning,
                    expected_field=expected_field,
                    known_entities=entities.model_dump(),
                    questions_asked=asked,
                    farm_context=farm_context or {},
                )
                llm_intent = llm_out.get("semantic_intent") or LEGACY_TO_SEMANTIC_INTENT.get(
                    llm_out.get("intent", ""), semantic_intent
                )
                if llm_intent in SemanticIntentMatcher.to_legacy_intent.__globals__["SEMANTIC_TO_LEGACY_INTENT"]:
                    semantic_intent = llm_intent  # type: ignore[assignment]
                model_confidence = float(llm_out.get("intent_confidence") or llm_out.get("confidence") or 0.75)
                corrected_transcript = llm_out.get("corrected_transcript")
                if llm_out.get("normalized_meaning"):
                    norm_info.normalized_meaning = str(llm_out["normalized_meaning"])
                # Merge validated LLM entities without overwriting prior/uncertain ones silently
                raw_llm_ent = llm_out.get("entities") or {}
                merged_dict = entities.model_dump()
                for k, v in raw_llm_ent.items():
                    if k in merged_dict and v not in (None, "", []):
                        if isinstance(merged_dict[k], list) and isinstance(v, list):
                            for item in v:
                                if item not in merged_dict[k]:
                                    merged_dict[k].append(item)
                        elif not merged_dict[k]:
                            merged_dict[k] = v
                entities = ExtractedEntities(**merged_dict)
                provider_mode = "live_llm"
                model_name = settings.NLP_MODEL
                provider_notice = f"Live inference via {settings.NLP_PROVIDER} ({settings.NLP_MODEL})."
            except Exception as exc:
                logger.warning("Live NLP provider failed (%s); falling back safely.", type(exc).__name__)
                provider_mode = "fallback_after_error"
                provider_notice = (
                    f"Configured model '{settings.NLP_MODEL}' failed ({type(exc).__name__}); "
                    "served by local Tamil/Tanglish semantic fallback."
                )

        # 7. Confidence-Based Decision & Clarification Engine
        decision = self.confidence_engine.evaluate(
            semantic_intent=semantic_intent,
            semantic_score=semantic_score,
            entities=entities,
            entity_confidence=entity_conf,
            questions_asked=asked,
            expected_field=expected_field,
            model_confidence=model_confidence,
            asr_agreement=speech_info.asr_agreement_score,
            requires_asr_confirmation=speech_info.requires_asr_confirmation,
            asr_confirmation_prompt=speech_info.confirmation_prompt_ta,
            farm_memory_context=farm_context,
            has_high_risk_terms=is_high_risk_query(speech_info.original_transcript),
        )

        legacy_intent = self.semantic_matcher.to_legacy_intent(
            semantic_intent,
            f"{speech_info.original_transcript} {norm_info.normalized_meaning}",
        )
        # Preserve expected "follow_up" legacy intent when replying to a prior question
        if expected_field and semantic_intent == "FOLLOW_UP":
            legacy_intent = "follow_up"

        requires_expert = (
            semantic_intent == "EXPERT_SUPPORT"
            or "high_risk_chemical_or_dosage_query" in decision["safety_flags"]
            or "uncertain_agricultural_entity" in decision["safety_flags"]
            or len(entities.reported_symptoms) >= 2
            or bool(entities.urgency_indicators)
        )

        return NLPAnalysisResult(
            intent=legacy_intent,
            semantic_intent=semantic_intent,
            intent_confidence=decision["intent_confidence"],
            decision_tier=decision["decision_tier"],
            language=norm_info.detected_language,
            original_message=message,
            original_transcript=speech_info.original_transcript,
            corrected_transcript=corrected_transcript,
            normalized_message=norm_info.normalized_meaning,
            normalized_meaning=norm_info.normalized_meaning,
            confidence=decision["intent_confidence"],
            entities=entities,
            missing_information=decision["missing_information"],
            next_action=decision["next_action"],
            clarification_required=decision["clarification_required"],
            clarification_field=decision["clarification_field"],
            clarification_question=decision["clarification_question"],
            requires_expert=requires_expert,
            safety_flags=decision["safety_flags"],
            uncertain_words=speech_info.uncertain_words,
            confidence_breakdown=decision["confidence_breakdown"],
            provider_mode=provider_mode,
            model_name=model_name,
            provider_notice=provider_notice,
        )

    def _call_openai_compatible(
        self,
        message: str,
        normalized_meaning: str,
        expected_field: Optional[str],
        known_entities: Dict[str, Any],
        questions_asked: List[str],
        farm_context: Dict[str, Any],
    ) -> Dict[str, Any]:
        settings = get_settings()
        url = f"{settings.NLP_BASE_URL.rstrip('/')}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if settings.NLP_API_KEY.strip():
            headers["Authorization"] = f"Bearer {settings.NLP_API_KEY.strip()}"

        user_prompt = json.dumps(
            {
                "farmer_transcript": message,
                "normalized_hint": normalized_meaning,
                "previous_question_field": expected_field,
                "known_entities_so_far": known_entities,
                "questions_already_asked": questions_asked,
                "farmer_memory_context": farm_context,
            },
            ensure_ascii=False,
        )

        payload = {
            "model": settings.NLP_MODEL,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        }

        resp = httpx.post(url, headers=headers, json=payload, timeout=settings.NLP_TIMEOUT_SECONDS)
        resp.raise_for_status()
        data = resp.json()
        raw_content = data["choices"][0]["message"]["content"]
        return json.loads(_extract_json_block(raw_content))
