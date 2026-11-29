"""Multi-turn Tamil-first agricultural Conversation Engine with semantic & Farm Memory context."""
import json
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.entities import Conversation, ConversationMessage, Crop, Farmer
from app.repositories.core_repos import ConversationRepository
from app.schemas.domain import (
    ConversationTurnRequest,
    ConversationTurnResponse,
    KnowledgeCitation,
    NLPAnalysisResult,
)
from app.services.knowledge.rag_service import KnowledgeService
from app.services.memory.memory_service import FarmMemoryService
from app.services.nlp.provider import NLPProviderService
from app.services.safety.safety_service import build_safety_response


CROP_TAMIL_NAMES = {
    "paddy": "நெல்",
    "banana": "வாழை",
    "tomato": "தக்காளி",
    "groundnut": "நிலக்கடலை",
    "cotton": "பருத்தி",
    "sugarcane": "கரும்பு",
    "maize": "சோளம்",
    "chilli": "மிளகாய்",
    "coconut": "தென்னை",
    "blackgram": "உளுந்து",
}


class ConversationEngine:
    """Orchestrates multi-turn context, Farm Memory, error-tolerant NLP, verified RAG, and safety guardrails."""

    def __init__(self, db: Session):
        self.db = db
        self.conv_repo = ConversationRepository(db)
        self.nlp_service = NLPProviderService()
        self.memory_service = FarmMemoryService(db)
        self.knowledge_service = KnowledgeService(db)

    def handle_turn(self, farmer: Farmer, req: ConversationTurnRequest) -> ConversationTurnResponse:
        conv: Optional[Conversation] = None
        if req.conversation_id:
            conv = self.conv_repo.get(req.conversation_id)
            if conv and conv.farmer_id != farmer.id:
                conv = None  # strict per-farmer isolation

        if not conv:
            conv = Conversation(
                farmer_id=farmer.id,
                crop_id=req.crop_id,
                title=req.message[:80],
                current_intent="unknown",
                language_detected="ta",
                extracted_entities_json="{}",
                questions_asked_json="[]",
                missing_information_json="[]",
                status="active",
            )
            conv = self.conv_repo.create(conv)

        known_entities: Dict[str, Any] = json.loads(conv.extracted_entities_json or "{}")
        questions_asked: List[str] = json.loads(conv.questions_asked_json or "[]")
        expected_field = conv.last_question_field

        # Pull farmer memory context (active crops, village/district, open cases)
        memory_ctx = self.memory_service.retrieve_relevant_context(
            farmer_id=farmer.id,
            query=req.message,
            crop_name=known_entities.get("crop_name"),
        )

        # Populate verified location from farmer profile so we never ask repeatedly
        if not known_entities.get("village") and memory_ctx.get("village"):
            known_entities["village"] = memory_ctx["village"]
        if not known_entities.get("district") and memory_ctx.get("district"):
            known_entities["district"] = memory_ctx["district"]

        # Run error-tolerant NLP analysis
        nlp: NLPAnalysisResult = self.nlp_service.analyze(
            message=req.message,
            expected_field=expected_field,
            known_entities=known_entities,
            questions_asked=questions_asked,
            farm_context=memory_ctx,
            asr_result=req.asr_result.model_dump() if req.asr_result else None,
        )

        # Merge newly extracted entities cleanly with prior conversation entities
        merged = dict(known_entities)
        new_ent = nlp.entities.model_dump()
        for k, v in new_ent.items():
            if v is not None and v != [] and v != {} and v != "":
                if k in {"reported_symptoms", "affected_plant_parts", "urgency_indicators"} and isinstance(v, list):
                    existing_list = list(merged.get(k) or [])
                    for item in v:
                        if item not in existing_list:
                            existing_list.append(item)
                    merged[k] = existing_list
                elif k == "uncertain_entities" and isinstance(v, dict):
                    merged[k] = {**(merged.get(k) or {}), **v}
                else:
                    merged[k] = v

        # Check active crop in Farm Memory to enrich crop variety/stage without overwriting user corrections
        matched_crop = None
        if merged.get("crop_name"):
            crops = self.db.query(Crop).filter(Crop.farmer_id == farmer.id, Crop.status == "active").all()
            for cp in crops:
                if merged["crop_name"].lower() in cp.crop_name.lower():
                    matched_crop = cp
                    if not conv.crop_id:
                        conv.crop_id = cp.id
                    if not merged.get("crop_variety") and cp.variety:
                        merged["crop_variety"] = cp.variety
                    break

        memory_ctx = self.memory_service.retrieve_relevant_context(
            farmer_id=farmer.id,
            query=req.message,
            crop_name=merged.get("crop_name"),
        )
        related_open_cases = memory_ctx.get("related_open_cases", [])

        # Determine if we retrieve verified agricultural knowledge
        citations: List[KnowledgeCitation] = []
        should_retrieve = nlp.semantic_intent in {
            "CROP_HEALTH_ISSUE",
            "FARM_ADVISORY",
            "FOLLOW_UP",
            "EXPERT_SUPPORT",
        } and nlp.decision_tier != "low"

        if should_retrieve:
            rag_query = " ".join(
                filter(
                    None,
                    [
                        merged.get("crop_name"),
                        " ".join(merged.get("reported_symptoms") or []),
                        nlp.normalized_meaning,
                        req.message,
                    ],
                )
            )
            citations = self.knowledge_service.search(
                query=rag_query,
                crop=merged.get("crop_name"),
                top_k=3,
            )

        safety = build_safety_response(nlp=nlp, citations=citations)

        # Save untouched original transcript + normalized meaning in conversation_messages
        farmer_msg = ConversationMessage(
            conversation_id=conv.id,
            sender="farmer",
            original_text=req.message,
            normalized_text=nlp.normalized_meaning,
            detected_language=nlp.language,
            intent=nlp.semantic_intent,
            confidence=nlp.intent_confidence,
            entities_json=json.dumps(merged, ensure_ascii=False),
            nlp_provider_used=f"{nlp.provider_mode}:{nlp.model_name}",
            audio_meta_json=json.dumps(
                {
                    "input_mode": req.input_mode,
                    "transcript_corrected_from": req.transcript_corrected_from,
                    "decision_tier": nlp.decision_tier,
                    "safety_flags": nlp.safety_flags,
                    **(req.audio_meta or {}),
                },
                ensure_ascii=False,
            ),
        )
        self.conv_repo.add_message(farmer_msg)

        # Compose Tamil-first + English reply
        reply_ta, reply_en, offer_expert = self._compose_reply(
            farmer=farmer,
            nlp=nlp,
            merged=merged,
            citations=citations,
            related_open_cases=related_open_cases,
            matched_crop=matched_crop,
        )

        # Update conversation state (track asked fields so we never ask twice)
        if nlp.clarification_field and nlp.clarification_field not in questions_asked:
            questions_asked.append(nlp.clarification_field)
            conv.last_question_field = nlp.clarification_field
        elif not nlp.clarification_required:
            conv.last_question_field = None

        if conv.current_intent == "unknown" or nlp.semantic_intent != "FOLLOW_UP":
            conv.current_intent = nlp.semantic_intent
        conv.language_detected = nlp.language
        conv.extracted_entities_json = json.dumps(merged, ensure_ascii=False)
        conv.questions_asked_json = json.dumps(questions_asked, ensure_ascii=False)
        conv.missing_information_json = json.dumps(nlp.missing_information, ensure_ascii=False)

        if merged.get("crop_name") and conv.title == req.message[:80]:
            crop_ta = CROP_TAMIL_NAMES.get(merged["crop_name"], merged["crop_name"])
            conv.title = f"{crop_ta} ({merged['crop_name']}) — {req.message[:55]}"
        self.db.commit()
        self.db.refresh(conv)

        # Save assistant message
        assistant_msg = ConversationMessage(
            conversation_id=conv.id,
            sender="assistant",
            original_text=reply_ta,
            normalized_text=reply_en,
            detected_language="ta",
            intent=conv.current_intent,
            confidence=nlp.intent_confidence,
            entities_json=json.dumps(merged, ensure_ascii=False),
            nlp_provider_used=f"{nlp.provider_mode}:{nlp.model_name}",
            safety_payload_json=safety.model_dump_json(),
            citations_json=json.dumps([c.model_dump() for c in citations], ensure_ascii=False),
        )
        self.conv_repo.add_message(assistant_msg)

        return ConversationTurnResponse(
            conversation_id=conv.id,
            farmer_id=farmer.id,
            nlp=nlp,
            reply_text=reply_ta,
            reply_text_ta=reply_ta,
            reply_text_en=reply_en,
            safety_structure=safety,
            citations=citations,
            offer_expert_support=offer_expert,
            related_open_cases=related_open_cases,
            extracted_entities=merged,
            questions_asked=questions_asked,
            missing_information=nlp.missing_information,
        )

    def _compose_reply(
        self,
        farmer: Farmer,
        nlp: NLPAnalysisResult,
        merged: Dict[str, Any],
        citations: List[KnowledgeCitation],
        related_open_cases: List[Dict[str, Any]],
        matched_crop: Optional[Crop],
    ) -> tuple[str, str, bool]:
        crop_en = merged.get("crop_name") or "பயிர்"
        crop_ta = CROP_TAMIL_NAMES.get(crop_en, crop_en)

        if nlp.semantic_intent == "GENERAL_GREETING":
            ta = (
                f"வணக்கம் {farmer.tamil_name or farmer.full_name}! "
                "உங்கள் பண்ணை அல்லது பயிரில் உள்ள பிரச்சனையைத் தமிழிலோ Tanglish-லோ சொல்லுங்கள். நான் உதவுகிறேன்."
            )
            en = f"Vanakkam {farmer.full_name}! Share your crop question or field issue in Tamil or Tanglish."
            return ta, en, False

        if nlp.next_action == "retrieve_case_status":
            if related_open_cases:
                lines = [
                    f"• {c['case_code']} ({c['crop_name']}): {c['status']} — {c['problem_title']}"
                    for c in related_open_cases
                ]
                ta = "உங்கள் நிலுவையில் உள்ள உதவி வழக்குகள்:\n" + "\n".join(lines) + "\n\nஇதில் தொடர் தகவல் சேர்க்க வேண்டுமா?"
                en = "Retrieved from Farm Memory — your open support cases:\n" + "\n".join(lines)
            else:
                ta = "தற்போது உங்கள் பெயரில் நிலுவையில் உள்ள வழக்குகள் எதுவும் இல்லை. புதிய பிரச்சனை இருந்தால் சொல்லுங்கள்."
                en = "You currently have no open support cases. Tell me if you want to report a new crop issue."
            return ta, en, False

        # Non-health operational intents (Market price, Weather, Buyer/Order/Payment/Logistics)
        if nlp.semantic_intent in {
            "MARKET_PRICE_QUERY",
            "WEATHER_QUERY",
            "BUYER_REQUIREMENT",
            "SELL_PRODUCE",
            "HARVEST_UPDATE",
            "LOGISTICS_SUPPORT",
            "EXPERT_SUPPORT",
        } and nlp.next_action != "ask_clarification":
            ta_map = {
                "MARKET_PRICE_QUERY": f"{crop_ta} சந்தை மற்றும் வாங்குபவர் விலை விவரங்களை FPO வாங்குபவர் இணைப்பு (Buyer Connect) வழியாக ஒருங்கிணைக்கலாம்.",
                "WEATHER_QUERY": "உள்ளூர் வானிலை மற்றும் மழை முன்னறிவிப்பு அடிப்படையில் பாசனம் மற்றும் அறுவடையைத் திட்டமிட FPO ஒருங்கிணைப்பாளர் உதவுவார்.",
                "BUYER_REQUIREMENT": "உங்கள் FPO-வில் பதிவு செய்யப்பட்டுள்ள வாங்குபவர் தேவைகளைப் பார்க்க FPO ஒருங்கிணைப்பாளரைத் தொடர்பு கொள்ளலாம்.",
                "SELL_PRODUCE": f"உங்கள் {crop_ta} விளைச்சலை FPO பயிர் திரட்டல் (Crop Aggregation) குழுவில் இணைத்து விற்பனைக்குப் பதிவு செய்யலாம்.",
                "HARVEST_UPDATE": f"உங்கள் {crop_ta} அறுவடைத் தகவல் குறிக்கப்பட்டது. 'என் பண்ணை' பகுதியில் அறுவடைத் தேதியையும் அளவையும் புதுப்பிக்கலாம்.",
                "LOGISTICS_SUPPORT": "அறுவடை போக்குவரத்து மற்றும் வண்டி ஏற்பாட்டிற்கு FPO ஆர்டர் & போக்குவரத்து பிரிவுக்குத் தகவல் அனுப்பலாம்.",
                "EXPERT_SUPPORT": "வேளாண் நிபுணர் நேரடி ஆலோசனைக்காக இதை உடனடியாக FPO உதவி வழக்காகப் பதிவு செய்யலாம்.",
            }
            ta = ta_map[nlp.semantic_intent]
            en = f"Intent recognized: {nlp.semantic_intent}. Ready to coordinate via FPO operations."
            return ta, en, nlp.semantic_intent == "EXPERT_SUPPORT"

        memory_prefix_ta = ""
        memory_prefix_en = ""
        if related_open_cases and not merged.get("_mentioned_open_case"):
            c0 = related_open_cases[0]
            memory_prefix_ta = (
                f"நினைவகம்: உங்கள் {c0['crop_name']} பயிருக்கு ஏற்கனவே '{c0['case_code']}' ({c0['status']}) வழக்கு உள்ளது.\n\n"
            )
            memory_prefix_en = (
                f"Farm Memory: You already have open case {c0['case_code']} ({c0['status']}) for {c0['crop_name']}. "
            )
        elif matched_crop and not (merged.get("crop_age") or merged.get("symptom_duration")):
            memory_prefix_ta = f"உங்கள் பண்ணை பதிவில் {crop_ta} ({matched_crop.variety or ''}) உள்ளது. "

        # Clarification question (one question at a time)
        if nlp.next_action == "ask_clarification" and nlp.clarification_question:
            ta = f"{memory_prefix_ta}{nlp.clarification_question}"
            en = f"{memory_prefix_en}Clarification requested: {nlp.clarification_question}"
            return ta, en, False

        # Verified guidance + agricultural safety + expert referral offer
        duration_or_age = merged.get("crop_age") or merged.get("symptom_duration") or "குறிப்பிடப்படவில்லை"
        if citations:
            top = citations[0]
            ta = (
                f"{memory_prefix_ta}"
                f"நீங்கள் தெரிவித்த தகவலின் படி ({crop_ta}, காலம்/வயது: {duration_or_age}, "
                f"பரவுதல்: {merged.get('symptom_distribution') or 'குறிப்பிடப்படவில்லை'}):\n\n"
                f"• சாத்தியமான காரணங்கள்: ஊட்டச்சத்து குறைபாடு, நீர் தேக்கம் அல்லது ஆரம்ப நிலை பூச்சி/நோய் அழுத்தம் இருக்கலாம் (இது உறுதிப்படுத்தப்பட்ட நோயறிதல் அல்ல).\n"
                f"• சரிபார்க்கப்பட்ட வழிகாட்டுதல் ({top.issuing_organization}): {top.excerpt}\n\n"
                "வேளாண் நிபுணர் ஆலோசனைக்காக இதை FPO உதவி வழக்காகப் பதிவு செய்ய விரும்புகிறீர்களா?"
            )
            en = (
                f"{memory_prefix_en}"
                f"Based on your details for {crop_en} (age/duration: {duration_or_age}, "
                f"spread: {merged.get('symptom_distribution') or 'not specified'}), "
                f"verified guidance from {top.issuing_organization} ({top.title}) has been retrieved. "
                "Would you like to create a support case for agricultural expert review?"
            )
            return ta, en, True

        ta = (
            f"{memory_prefix_ta}"
            "உங்கள் விவரங்களுக்குப் பொருந்தக்கூடிய சரிபார்க்கப்பட்ட TNAU/ICAR ஆவணம் உடனடியாகக் கிடைக்கவில்லை. "
            "தவறான மருந்து அளவைத் தவிர்க்க, இதை FPO வேளாண் நிபுணருக்கு அனுப்பி உதவி வழக்கு பதிவு செய்யட்டுமா?"
        )
        en = (
            "No exact verified TNAU/ICAR match was found for these parameters. "
            "To keep guidance safe, would you like to submit a support case to an FPO agricultural expert?"
        )
        return ta, en, True
