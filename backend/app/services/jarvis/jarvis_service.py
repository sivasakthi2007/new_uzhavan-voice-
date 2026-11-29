"""Unified Global JARVIS AI Intelligence Service (Shared across Smartphone & IVR)."""
from datetime import date, datetime, timedelta, timezone
import json
import re
import threading
import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.entities import (
    AuditLog,
    BuyerRequirement,
    Crop,
    Farm,
    Farmer,
    HarvestListing,
    Order,
    Payment,
    PreOrderBooking,
    SupportCase,
    User,
)
from app.schemas.domain import ConversationTurnRequest
from app.services.conversation.engine import ConversationEngine
from app.services.jarvis.intent_resolver import resolve_smart_intent
from app.services.jarvis.mistake_corrector import MistakeCorrectionEngine
from app.services.jarvis.tool_registry import ROUTE_REGISTRY, check_tool_permission
from app.services.jarvis.word_intelligence import WordIntelligenceEngine, record_unknown_term
from app.services.jarvis.vocabulary_registry import (
    detect_crop,
    detect_date,
    detect_location,
    detect_ordinal_index,
    detect_quantity,
)
from app.services.memory.memory_service import FarmMemoryService
from app.services.telephony.provider import create_callback_request
from app.services.voice.speech_processor import SpeechRecognitionProcessor


_SESSION_LOCK = threading.Lock()
_SESSIONS: Dict[str, Dict[str, Any]] = {}


def _get_or_create_session(user: User, session_id: Optional[str]) -> Dict[str, Any]:
    sid = session_id or f"jarvis-{user.id}-default"
    with _SESSION_LOCK:
        if sid not in _SESSIONS:
            _SESSIONS[sid] = {
                "session_id": sid,
                "user_id": user.id,
                "role": user.role,
                "current_route": None,
                "previous_route": None,
                "current_tab": None,
                "last_results_type": None,
                "last_results": [],
                "selected_record": None,
                "active_form": None,
                "pending_confirmation": None,
                "pending_clarification": None,
                "active_topic": None,
                "last_response_ta": "",
                "last_response_en": "",
                "history": [],
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        return _SESSIONS[sid]


def get_session_snapshot(user: User, session_id: Optional[str]) -> Dict[str, Any]:
    return _get_or_create_session(user, session_id)


def clear_session(user: User, session_id: Optional[str]) -> None:
    sid = session_id or f"jarvis-{user.id}-default"
    with _SESSION_LOCK:
        _SESSIONS.pop(sid, None)


def _write_audit(
    db: Session,
    entity_type: str,
    entity_id: int,
    action: str,
    user: User,
    details: Dict[str, Any],
) -> None:
    log = AuditLog(
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        actor_user_id=user.id,
        actor_role=user.role,
        actor_name=user.full_name,
        details_json=json.dumps(details, ensure_ascii=False),
    )
    db.add(log)
    db.commit()


class JarvisIntelligenceService:
    """
    Unified Tamil-first, context-aware, confidence-gated AI intelligence layer.
    Handles navigation, record retrieval, multi-turn form filling, pronoun resolution,
    explicit confirmation for Category C actions, and fallback to Vivasayi Kural advisory.
    """

    def __init__(self, db: Session) -> None:
        self.db = db
        self.speech_processor = SpeechRecognitionProcessor()
        self.mistake_corrector = MistakeCorrectionEngine()
        self.word_engine = WordIntelligenceEngine()

    def _resolve_farmer(self, user: User, farmer_id: Optional[int] = None) -> Optional[Farmer]:
        if user.role == "farmer":
            return self.db.query(Farmer).filter(Farmer.user_id == user.id).first()
        if farmer_id:
            return self.db.query(Farmer).filter(Farmer.id == farmer_id).first()
        return self.db.query(Farmer).order_by(Farmer.id.asc()).first()

    def _result(
        self,
        session: Dict[str, Any],
        reply_ta: str,
        reply_en: str,
        tool_used: Optional[str] = None,
        category: str = "A",
        navigation: Optional[Dict[str, Any]] = None,
        form_patch: Optional[Dict[str, Any]] = None,
        data: Optional[Any] = None,
        requires_confirmation: bool = False,
        confidence_warning: Optional[str] = None,
        status: str = "ok",
        intent_confidence: Optional[float] = None,
        intent_method: Optional[str] = None,
    ) -> Dict[str, Any]:
        session["last_response_ta"] = reply_ta
        session["last_response_en"] = reply_en
        session["updated_at"] = datetime.now(timezone.utc).isoformat()
        corr_info = session.get("last_correction") or {}
        return {
            "session_id": session["session_id"],
            "status": status,
            "tool_used": tool_used,
            "action_category": category,
            "reply_ta": reply_ta,
            "reply_en": reply_en,
            "original_transcript": corr_info.get("original_transcript"),
            "corrected_transcript": corr_info.get("corrected_transcript"),
            "applied_corrections": corr_info.get("applied_corrections", []),
            "navigation": navigation,
            "form_patch": form_patch,
            "active_form": session.get("active_form"),
            "pending_confirmation": session.get("pending_confirmation"),
            "pending_clarification": session.get("pending_clarification"),
            "selected_record": session.get("selected_record"),
            "requires_confirmation": requires_confirmation,
            "confidence_warning": confidence_warning,
            "intent_confidence": intent_confidence,
            "intent_method": intent_method,
            "data": data,
        }

    def handle_turn(
        self,
        user: User,
        message: str,
        session_id: Optional[str] = None,
        current_route: Optional[str] = None,
        current_tab: Optional[str] = None,
        channel: str = "smartphone_web",
        asr_confidence: Optional[float] = None,
        audio_quality: Optional[Dict[str, Any]] = None,
        confirm_action: Optional[bool] = None,
        farmer_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        session = _get_or_create_session(user, session_id)
        if current_route and current_route != session.get("current_route"):
            session["previous_route"] = session.get("current_route")
            session["current_route"] = current_route
        if current_tab:
            session["current_tab"] = current_tab

        raw_text = (message or "").strip()
        # Apply 5-layer mistake word correction while preserving original_transcript separately
        corr = self.mistake_corrector.correct(
            raw_text,
            current_route=session.get("current_route"),
            user_role=user.role,
        )
        effective_text = corr["corrected_transcript"] or raw_text
        session["last_correction"] = corr
        raw_text = effective_text
        lowered = raw_text.lower()

        # 0. Security guard: never collect UPI PIN, bank password, or OTP
        if any(k in lowered for k in ["upi pin", "bank password", "atm pin", "cvv", "otp"]):
            return self._result(
                session,
                reply_ta="பாதுகாப்புக் காரணங்களுக்காக UPI PIN, வங்கி கடவுச்சொல் அல்லது OTP-ஐ எப்போதும் பகிர வேண்டாம்.",
                reply_en="For your security, never share UPI PINs, bank passwords, or OTPs with Kural AI.",
                tool_used="security_guard",
                category="D",
                status="blocked_security",
            )

        # 1. Explicit UI confirmation button or voice confirm/cancel
        if confirm_action is True and session.get("pending_confirmation"):
            return self._execute_pending_confirmation(user, session, channel)
        if confirm_action is False and (session.get("pending_confirmation") or session.get("active_form")):
            session["pending_confirmation"] = None
            session["active_form"] = None
            return self._result(
                session,
                reply_ta="சரி, இந்தப் பதிவு ரத்து செய்யப்பட்டது.",
                reply_en="Okay, cancelled.",
                tool_used="cancel_form_flow",
                category="B",
                form_patch={"cancelled": True},
            )

        if not raw_text:
            return self._result(
                session,
                reply_ta="என்ன செய்ய வேண்டும் என்று சொல்லுங்கள். (எ.கா: 'My Farm open pannu', 'Nel listing create pannu')",
                reply_en="Please tell me what you would like to do.",
                status="clarification",
            )

        # 2. Noise / Low ASR confidence gate (never silently submit important actions)
        speech_eval = self.speech_processor.process(raw_text)
        if (asr_confidence is not None and asr_confidence < 0.50) or (
            audio_quality and audio_quality.get("is_too_noisy") and len(raw_text.split()) <= 1
        ):
            return self._result(
                session,
                reply_ta="சத்தம் அதிகமாக இருக்கிறது. கொஞ்சம் அருகில் பேச முடியுமா?",
                reply_en="Background noise is high or speech was unclear. Could you move closer to the mic or repeat?",
                confidence_warning="low_asr_confidence",
                status="clarification",
            )

        # 3. Interruption / Stop / Cancel commands
        if lowered in {"stop", "niruthu", "நிறுத்து", "cancel", "vendam", "வேண்டாம்"} or "cancel this listing" in lowered:
            session["pending_confirmation"] = None
            session["active_form"] = None
            return self._result(
                session,
                reply_ta="சரி, நிறுத்தப்பட்டது.",
                reply_en="Stopped and cleared pending draft.",
                tool_used="cancel_form_flow",
                category="B",
                form_patch={"cancelled": True},
            )

        # 4. Handle pending Category C confirmation via voice
        if session.get("pending_confirmation"):
            # Check field-correction intent BEFORE confirmation words (e.g. "quantity change pannu")
            if session.get("active_form") and any(
                w in lowered for w in ["change", "thappa", "correct", "edit", "மாற்று", "தவறு"]
            ):
                session["pending_confirmation"] = None
                return self._handle_active_form_turn(user, session, raw_text, farmer_id)
            if any(w in lowered for w in ["yes", "confirm", "ok", "aama", "aamam", "confirm pannu", "create pannu", "சரி", "ஆமாம்", "உறுதி"]):
                return self._execute_pending_confirmation(user, session, channel)
            if any(w in lowered for w in ["no", "illa", "illai", "cancel", "vendam", "இல்லை", "வேண்டாம்"]):
                session["pending_confirmation"] = None
                session["active_form"] = None
                return self._result(
                    session,
                    reply_ta="சரி, செயல் ரத்து செய்யப்பட்டது.",
                    reply_en="Action cancelled.",
                    tool_used="cancel_form_flow",
                    category="B",
                    form_patch={"cancelled": True},
                )

        # 4b. Handle pending clarification ("Neenga My Farm open panna sollureengala?")
        if session.get("pending_clarification"):
            pending_entry = session["pending_clarification"]
            if any(w in lowered for w in ["yes", "aama", "aamam", "ok", "சரி", "ஆமாம்"]):
                session["pending_clarification"] = None
                return self._dispatch_smart_intent(
                    user, session, pending_entry, raw_text, farmer_id, confidence=0.92, method="clarification_confirmed"
                )
            if any(w in lowered for w in ["no", "illa", "illai", "இல்லை", "வேண்டாம்"]):
                session["pending_clarification"] = None
                corrected = re.sub(r"\b(no|illa|illai)\b|இல்லை|வேண்டாம்", "", raw_text, flags=re.IGNORECASE).strip(" ,.")
                if corrected:
                    return self.handle_turn(
                        user=user,
                        message=corrected,
                        session_id=session["session_id"],
                        current_route=session.get("current_route"),
                        current_tab=session.get("current_tab"),
                        channel=channel,
                        asr_confidence=asr_confidence,
                        audio_quality=audio_quality,
                        farmer_id=farmer_id,
                    )
                return self._result(
                    session,
                    reply_ta="சரி, எந்தப் பக்கம் அல்லது செயல் வேண்டும் என்று சொல்லுங்கள்.",
                    reply_en="Okay, please tell me which page or action you want.",
                    status="clarification",
                )

        # 4c. Handle active single-word topic follow-up (e.g. user said "Payment", now replies "Pending")
        if session.get("active_topic"):
            topic = session.pop("active_topic")
            if topic == "payment":
                if any(w in lowered for w in ["pending", "நிலுவை", "balance", "due"]):
                    return self._handle_get_payments(user, session, farmer_id, filter_mode="pending")
                if any(w in lowered for w in ["paid", "பெற்றது", "completed"]):
                    return self._handle_get_payments(user, session, farmer_id, filter_mode="paid")
                if any(w in lowered for w in ["transaction", "history", "பரிவர்த்தனை"]):
                    return self._handle_get_payments(user, session, farmer_id, filter_mode="transactions")
            if topic == "order" and any(w in lowered for w in ["status", "latest", "tracking", "நிலை"]):
                return self._handle_get_orders(user, session, farmer_id)
            if topic == "crop" and any(w in lowered for w in ["record", "details", "stage", "விவரம்"]):
                return self._handle_get_crops(user, session, farmer_id)
            if topic == "support" and any(w in lowered for w in ["callback", "call", "அழை"]):
                return self._prepare_callback_request(user, session, raw_text, farmer_id)

        # 5. Handle active multi-turn form filling
        if session.get("active_form"):
            return self._handle_active_form_turn(user, session, raw_text, farmer_id)

        # 6. Start multi-turn Harvest Listing creation ("Nel listing create pannu" / "sell produce")
        if any(k in lowered for k in ["listing create", "create listing", "listing podu", "sell panna", "விற்பனை பதிவு", "listing"]):
            if any(k in lowered for k in ["status", "enna", "check", "kaattu", "பார்", "என்ன"]):
                return self._handle_search_listings(user, session, raw_text, farmer_id)
            return self._start_harvest_listing_form(user, session, raw_text, farmer_id)

        # 7. Support / FPO Callback requests
        if any(k in lowered for k in ["fpo officer", "callback", "call back", "fpo call", "அழைப்பு", "திரும்ப அழை"]):
            return self._prepare_callback_request(user, session, raw_text, farmer_id)

        if any(k in lowered for k in ["support request", "help request", "expert support", "உதவி வழக்கு", "புகார்"]):
            return self._prepare_support_case(user, session, raw_text, farmer_id)

        # 8. Context-aware ordinal / pronoun resolution on orders ("First order open pannu", "First one details kaattu", "Adha cancel pannu")
        if any(k in lowered for k in ["first order", "second order", "mudhal order", "first one", "second one", "adhoda payment", "andha order", "order details"]):
            return self._handle_order_followup(user, session, raw_text, farmer_id)

        if any(k in lowered for k in ["adha cancel", "cancel this order", "cancel order"]) and session.get("selected_record"):
            sel = session["selected_record"]
            session["pending_confirmation"] = {
                "tool": "cancel_selected_record",
                "payload": sel,
            }
            return self._result(
                session,
                reply_ta=f"தேர்ந்தெடுக்கப்பட்ட {sel.get('order_code') or sel.get('code') or 'பதிவை'} ரத்து செய்ய வேண்டுமா? இது முக்கியமான செயல். உறுதிப்படுத்த 'ஆமாம்' எனக் கூறவும்.",
                reply_en=f"Do you want to request cancellation for {sel.get('order_code') or sel.get('code') or 'this record'}? Please confirm explicitly.",
                tool_used="cancel_selected_record",
                category="C",
                requires_confirmation=True,
                data=sel,
            )

        # 9. Navigation & Tab commands
        nav_result = self._try_navigation(user, session, raw_text)
        if nav_result:
            return nav_result

        # 10. Read-only domain queries (Category A)
        if any(k in lowered for k in ["crop details", "en crop", "crops", "பயிர் விவரம்", "பயிர்கள்"]):
            return self._handle_get_crops(user, session, farmer_id)

        if any(k in lowered for k in ["farm details", "en farm", "my farm", "நில விவரம்"]):
            return self._handle_get_farms(user, session, farmer_id)

        if any(k in lowered for k in ["buyer requirement", "buyer need", "வாங்குபவர் தேவை"]):
            return self._handle_search_buyer_requirements(user, session, raw_text)

        if any(k in lowered for k in ["orders", "order status", "என் ஆர்டர்", "ஆர்டர்கள்"]):
            return self._handle_get_orders(user, session, farmer_id)

        if any(k in lowered for k in ["payment", "pending evlo", "paid", "பணம்", "கட்டணம்"]):
            # Single-word "Payment" / "பணம்" -> ask dynamic contextual question without navigating
            if len(lowered.split()) == 1 and lowered in {"payment", "payments", "பணம்", "கட்டணம்", "panam"}:
                topic_hit = self.word_engine.detect_topic(raw_text)
                if topic_hit:
                    session["active_topic"] = topic_hit["topic_key"]
                    q = topic_hit["entry"]["contextual_questions"]
                    return self._result(
                        session,
                        reply_ta=q["ta"],
                        reply_en=q["en"],
                        tool_used="word_topic_clarification",
                        category="A",
                        status="clarification",
                    )
            fmode = "pending" if "pending" in lowered or "varala" in lowered or "நிலுவை" in raw_text else (
                "paid" if "paid" in lowered else "all"
            )
            conv_mode = any(w in lowered for w in ["varala", "enna aachu", "why", "delay", "ஏன்", "என்ன ஆச்சு"])
            return self._handle_get_payments(user, session, farmer_id, filter_mode=fmode, conversational=conv_mode)

        if any(k in lowered for k in ["market price", "vilai", "விலை", "சந்தை விலை"]):
            return self._handle_get_market_prices(user, session, raw_text)

        if any(k in lowered for k in ["farm memory", "previous crop", "நினைவகம்"]):
            return self._handle_farm_memory(user, session, raw_text, farmer_id)

        # 10b. Hybrid Smart Intent Recognition (Alias + Fuzzy + Semantic + Confidence Gate)
        smart = resolve_smart_intent(
            raw_text,
            user_role=user.role,
            current_route=session.get("current_route"),
            asr_confidence=asr_confidence,
        )
        if smart["matched"]:
            if not smart["role_authorized"] and smart["decision"] in {"execute_direct", "execute_unambiguous"}:
                dest = ROUTE_REGISTRY[smart["entry"]["destination_key"]]
                return self._result(
                    session,
                    reply_ta=f"உங்கள் கணக்கு ({user.role}) இந்தப் பக்கத்தைத் திறக்க அனுமதி இல்லை.",
                    reply_en=f"Your role ({user.role}) does not have access to {dest['en']}.",
                    tool_used="navigate_to_page",
                    category="A",
                    status="unauthorized",
                    intent_confidence=smart["confidence"],
                    intent_method=smart["method"],
                )
            if smart["decision"] == "clarify":
                entry = smart["entry"]
                dest = ROUTE_REGISTRY[entry["destination_key"]]
                session["pending_clarification"] = entry
                alt_txt = ""
                if smart.get("ambiguous") and smart.get("alternate"):
                    alt_dest = ROUTE_REGISTRY[smart["alternate"]["destination_key"]]
                    alt_txt = f" or {alt_dest['en']}"
                return self._result(
                    session,
                    reply_ta=f"நீங்கள் {dest['ta']} ({dest['en']}) திறக்கச் சொல்கிறீர்களா? ('ஆமாம்' அல்லது 'இல்லை, <சரியான பக்கம்>' எனக் கூறவும்)",
                    reply_en=f"Did you mean {dest['en']}{alt_txt}? Say 'Yes' or 'No, <correct page>'.",
                    tool_used="smart_intent_clarification",
                    category="A",
                    status="clarification",
                    confidence_warning="ambiguous_or_medium_confidence",
                    intent_confidence=smart["confidence"],
                    intent_method=smart["method"],
                )
            if smart["decision"] in {"execute_direct", "execute_unambiguous"}:
                return self._dispatch_smart_intent(
                    user,
                    session,
                    smart["entry"],
                    raw_text,
                    farmer_id,
                    confidence=smart["confidence"],
                    method=smart["method"],
                )

        # 11. General agricultural advisory fallback -> existing Vivasayi Kural ConversationEngine
        farmer = self._resolve_farmer(user, farmer_id)
        if farmer:
            conv_engine = ConversationEngine(self.db)
            turn = conv_engine.handle_turn(
                farmer=farmer,
                req=ConversationTurnRequest(
                    message=raw_text,
                    farmer_id=farmer.id,
                    input_mode="voice" if channel == "smartphone_web" else "text",
                ),
            )
            if getattr(turn.nlp, "intent", None) == "UNKNOWN_INTENT" or (
                getattr(turn.nlp, "clarification_required", False) and not turn.citations
            ):
                record_unknown_term(raw_text, route=session.get("current_route"), role=user.role)
                return self._result(
                    session,
                    reply_ta=f"நீங்கள் '{raw_text}' என்று சொன்னீர்களா? சரியாகப் புரியவில்லை. 'My Farm open pannu', 'En crop details kaattu' அல்லது 'Nel listing create pannu' எனக் கூறலாம்.",
                    reply_en=f"Did you say '{raw_text}'? I could not match an action. Try 'My Farm open pannu', 'En crop details kaattu', or 'Nel listing create pannu'.",
                    tool_used="vivasayi_kural_advisory",
                    category="A",
                    confidence_warning="unknown_intent",
                    status="clarification",
                    data={
                        "conversation_id": turn.conversation_id,
                        "intent": turn.nlp.intent,
                        "recognized_text": raw_text,
                    },
                )
            return self._result(
                session,
                reply_ta=turn.reply_text_ta or turn.reply_text,
                reply_en=turn.reply_text_en or turn.reply_text,
                tool_used="vivasayi_kural_advisory",
                category="A",
                data={
                    "conversation_id": turn.conversation_id,
                    "intent": turn.nlp.intent,
                    "citations": [c.model_dump() for c in turn.citations],
                },
            )

        return self._result(
            session,
            reply_ta="மன்னிக்கவும், நீங்கள் கேட்டதைப் புரிந்துகொள்ள முடியவில்லை. 'My Farm open pannu' அல்லது 'Nel listing create pannu' என்று சொல்லலாம்.",
            reply_en="Sorry, I could not match that command. Try 'My Farm open pannu' or 'Nel listing create pannu'.",
            status="clarification",
        )

    def _dispatch_smart_intent(
        self,
        user: User,
        session: Dict[str, Any],
        entry: Dict[str, Any],
        raw_text: str,
        farmer_id: Optional[int],
        confidence: float,
        method: str,
    ) -> Dict[str, Any]:
        intent = entry["intent"]
        dest_key = entry["destination_key"]

        if intent == "CREATE_HARVEST_LISTING":
            res = self._start_harvest_listing_form(user, session, raw_text, farmer_id)
            res["intent_confidence"] = confidence
            res["intent_method"] = method
            return res
        if intent == "GET_CROP_DETAILS":
            res = self._handle_get_crops(user, session, farmer_id)
            res["intent_confidence"] = confidence
            res["intent_method"] = method
            return res
        if intent == "GET_ORDERS":
            res = self._handle_get_orders(user, session, farmer_id)
            res["navigation"] = {"path": ROUTE_REGISTRY["orders"]["path"]} if user.role == "farmer" else None
            res["intent_confidence"] = confidence
            res["intent_method"] = method
            return res
        if intent == "GET_PAYMENTS":
            res = self._handle_get_payments(user, session, farmer_id)
            res["navigation"] = {"path": ROUTE_REGISTRY["payments"]["path"]} if user.role == "farmer" else None
            res["intent_confidence"] = confidence
            res["intent_method"] = method
            return res
        if intent == "GET_MARKET_INFO":
            res = self._handle_get_market_prices(user, session, raw_text)
            res["intent_confidence"] = confidence
            res["intent_method"] = method
            return res
        if intent == "NAVIGATE_BUYER_REQUIREMENTS":
            res = self._handle_search_buyer_requirements(user, session, raw_text)
            if user.role == "farmer":
                res["navigation"] = {"path": ROUTE_REGISTRY["buyer_requirements"]["path"], "tab": "requirements"}
            res["intent_confidence"] = confidence
            res["intent_method"] = method
            return res

        # Default navigation command
        dest = ROUTE_REGISTRY[dest_key]
        if user.role not in dest["roles"]:
            return self._result(
                session,
                reply_ta=f"உங்கள் கணக்கு ({user.role}) இந்தப் பக்கத்தைத் திறக்க அனுமதி இல்லை.",
                reply_en=f"Your role ({user.role}) does not have access to {dest['en']}.",
                tool_used="navigate_to_page",
                category="A",
                status="unauthorized",
                intent_confidence=confidence,
                intent_method=method,
            )
        check_tool_permission("navigate_to_page", user.role)
        session["previous_route"] = session.get("current_route")
        session["current_route"] = dest["path"]
        session["current_tab"] = dest.get("tab")
        return self._result(
            session,
            reply_ta=f"{dest['ta']} பக்கத்தைத் திறக்கிறேன்.",
            reply_en=f"Opening {dest['en']}.",
            tool_used="navigate_to_page",
            category="A",
            navigation={"path": dest["path"], "tab": dest.get("tab"), "label_ta": dest["ta"], "label_en": dest["en"]},
            intent_confidence=confidence,
            intent_method=method,
        )

    # --- Navigation ---
    def _try_navigation(self, user: User, session: Dict[str, Any], text: str) -> Optional[Dict[str, Any]]:
        lowered = text.lower()
        is_nav_verb = any(v in lowered for v in ["open", "po", "go to", "page", "திரை", "செல்", "திற", "போ"])
        if not is_nav_verb:
            return None

        if any(k in lowered for k in ["back po", "previous page", "go back", "பின் செல்"]):
            check_tool_permission("go_back", user.role)
            target = session.get("previous_route") or ("/farmer/home" if user.role == "farmer" else "/fpo/overview")
            return self._result(
                session,
                reply_ta="முந்தைய பக்கத்திற்குச் செல்கிறேன்.",
                reply_en="Going back to the previous page.",
                tool_used="go_back",
                category="A",
                navigation={"path": target, "action": "back"},
            )

        keyword_map = [
            (["buyer requirement", "வாங்குபவர் தேவை"], "buyer_requirements"),
            (["pre-booking", "prebooking", "முன்பதிவு"], "prebookings"),
            (["buy sell", "market connect", "market", "சந்தை"], "market"),
            (["my farm", "farm", "நிலம்"], "farm"),
            (["expected harvest", "எதிர்பார்க்கும் அறுவடை"], "expected_harvest"),
            (["payment", "பணம்"], "payments"),
            (["order", "ஆர்டர்"], "orders"),
            (["ivr", "button phone", "பட்டன் போன்"], "ivr_simulator"),
            (["communication", "multichannel", "தொடர்பு மையம்"], "fpo_communications"),
            (["support", "உதவி"], "support"),
            (["memory", "நினைவகம்"], "memory"),
            (["voice", "vivasayi kural", "பேசு"], "voice"),
            (["fpo overview", "fpo dashboard"], "fpo_overview"),
            (["buyer portal"], "buyer_portal"),
            (["transporter"], "transporter_portal"),
            (["home", "main menu", "முகப்பு"], "home" if user.role == "farmer" else "fpo_overview"),
        ]

        for keys, route_key in keyword_map:
            if any(k in lowered for k in keys):
                dest = ROUTE_REGISTRY[route_key]
                if user.role not in dest["roles"]:
                    return self._result(
                        session,
                        reply_ta=f"உங்கள் கணக்கு ({user.role}) இந்தப் பக்கத்தைத் திறக்க அனுமதி இல்லை.",
                        reply_en=f"Your role ({user.role}) does not have access to {dest['en']}.",
                        tool_used="navigate_to_page",
                        category="A",
                        status="unauthorized",
                    )
                check_tool_permission("navigate_to_page", user.role)
                session["previous_route"] = session.get("current_route")
                session["current_route"] = dest["path"]
                session["current_tab"] = dest.get("tab")
                return self._result(
                    session,
                    reply_ta=f"{dest['ta']} பக்கத்தைத் திறக்கிறேன்.",
                    reply_en=f"Opening {dest['en']}.",
                    tool_used="navigate_to_page",
                    category="A",
                    navigation={"path": dest["path"], "tab": dest.get("tab"), "label_ta": dest["ta"], "label_en": dest["en"]},
                )
        return None

    # --- Multi-Turn Harvest Listing Form ---
    def _start_harvest_listing_form(
        self, user: User, session: Dict[str, Any], text: str, farmer_id: Optional[int]
    ) -> Dict[str, Any]:
        check_tool_permission("create_harvest_listing", user.role)
        farmer = self._resolve_farmer(user, farmer_id)
        if not farmer:
            return self._result(session, "விவசாயி விவரம் கிடைக்கவில்லை.", "Farmer profile not found.", status="error")

        farm = self.db.query(Farm).filter(Farm.farmer_id == farmer.id).first()
        crop_info = detect_crop(text)
        qty_info = detect_quantity(text)
        date_val = detect_date(text)
        loc_val = detect_location(text) or (farm.village if farm else farmer.village)

        draft = {
            "form_type": "create_harvest_listing",
            "farmer_id": farmer.id,
            "farm_id": farm.id if farm else None,
            "crop_name": crop_info["crop_name"] if crop_info else None,
            "crop_name_ta": crop_info["crop_name_ta"] if crop_info else None,
            "quantity_kg": qty_info["quantity_kg"] if qty_info else None,
            "quantity_display": f"{int(qty_info['raw_value'])} {qty_info['unit_ta']} ({int(qty_info['quantity_kg'])} கிலோ)" if qty_info else None,
            "expected_harvest_date": date_val,
            "harvest_location": loc_val,
            "district": farm.district if farm else farmer.district,
            "expected_price_per_kg": crop_info["default_price_per_kg"] if crop_info else 25.0,
            "idempotency_key": f"jarvis-hl-{uuid.uuid4().hex[:12]}",
        }
        session["active_form"] = draft
        session["current_route"] = "/farmer/market?tab=available"
        session["current_tab"] = "available"
        return self._prompt_next_listing_question(session, navigate=True)

    def _handle_active_form_turn(
        self, user: User, session: Dict[str, Any], text: str, farmer_id: Optional[int]
    ) -> Dict[str, Any]:
        draft = session["active_form"]
        lowered = text.lower()

        if "review" in lowered or "details" in lowered or "சரிபார்" in text:
            return self._prompt_next_listing_question(session, force_review=True)

        # Handle field correction requests ("quantity change pannu", "date thappa irukku")
        if any(w in lowered for w in ["change", "thappa", "correct", "மாற்று", "தவறு"]):
            if any(w in lowered for w in ["quantity", "qty", "moottai", "kg", "அளவு"]):
                new_qty = detect_quantity(text)
                if new_qty:
                    draft["quantity_kg"] = new_qty["quantity_kg"]
                    draft["quantity_display"] = f"{int(new_qty['raw_value'])} {new_qty['unit_ta']} ({int(new_qty['quantity_kg'])} கிலோ)"
                else:
                    draft["quantity_kg"] = None
                    draft["quantity_display"] = None
                    return self._result(
                        session,
                        reply_ta="சரி, புதிய அளவைச் சொல்லுங்கள் (எ.கா: '50 மூட்டை' அல்லது '1000 கிலோ').",
                        reply_en="Okay, what is the new quantity?",
                        tool_used="update_form_field",
                        category="B",
                        form_patch=draft,
                    )
            elif any(w in lowered for w in ["date", "thethi", "தேதி"]):
                new_date = detect_date(text)
                if new_date:
                    draft["expected_harvest_date"] = new_date
                else:
                    draft["expected_harvest_date"] = None
                    return self._result(
                        session,
                        reply_ta="சரி, புதிய அறுவடைத் தேதியைச் சொல்லுங்கள் (எ.கா: 'டிசம்பர் 15').",
                        reply_en="Okay, what is the new expected harvest date?",
                        tool_used="update_form_field",
                        category="B",
                        form_patch=draft,
                    )
            elif any(w in lowered for w in ["location", "oor", "village", "ஊர்"]):
                new_loc = detect_location(text)
                if new_loc:
                    draft["harvest_location"] = new_loc
                else:
                    draft["harvest_location"] = None
                    return self._result(
                        session,
                        reply_ta="சரி, எந்த ஊர் அல்லது கிராமம் என்று சொல்லுங்கள்.",
                        reply_en="Okay, please tell me the harvest village/location.",
                        tool_used="update_form_field",
                        category="B",
                        form_patch=draft,
                    )

        # Otherwise populate whichever fields are present or missing
        crop_hit = detect_crop(text)
        if crop_hit and not draft.get("crop_name"):
            draft["crop_name"] = crop_hit["crop_name"]
            draft["crop_name_ta"] = crop_hit["crop_name_ta"]
            draft["expected_price_per_kg"] = crop_hit["default_price_per_kg"]

        qty_hit = detect_quantity(text)
        if qty_hit and (not draft.get("quantity_kg") or any(w in lowered for w in ["moottai", "bag", "kg", "மூட்டை", "கிலோ"])):
            draft["quantity_kg"] = qty_hit["quantity_kg"]
            draft["quantity_display"] = f"{int(qty_hit['raw_value'])} {qty_hit['unit_ta']} ({int(qty_hit['quantity_kg'])} கிலோ)"

        date_hit = detect_date(text)
        if date_hit:
            draft["expected_harvest_date"] = date_hit

        loc_hit = detect_location(text)
        if loc_hit:
            draft["harvest_location"] = loc_hit

        return self._prompt_next_listing_question(session)

    def _prompt_next_listing_question(
        self, session: Dict[str, Any], navigate: bool = False, force_review: bool = False
    ) -> Dict[str, Any]:
        draft = session["active_form"]
        nav = {"path": "/farmer/market?tab=available", "tab": "available"} if navigate else None

        if not draft.get("crop_name"):
            return self._result(
                session,
                reply_ta="எந்தப் பயிர் விற்பனை செய்ய வேண்டும்? (எ.கா: நெல், தேங்காய், வாழை)",
                reply_en="Which crop would you like to list for sale?",
                tool_used="start_form_flow",
                category="B",
                navigation=nav,
                form_patch=draft,
            )

        if not draft.get("quantity_kg"):
            return self._result(
                session,
                reply_ta=f"எவ்வளவு அளவு {draft.get('crop_name_ta') or draft['crop_name']} உள்ளது? (எ.கா: 50 மூட்டை)",
                reply_en=f"How much {draft['crop_name']} do you have? (e.g. 50 bags)",
                tool_used="update_form_field",
                category="B",
                navigation=nav,
                form_patch=draft,
            )

        if not draft.get("expected_harvest_date"):
            return self._result(
                session,
                reply_ta="அறுவடை தேதி என்ன? (எ.கா: டிசம்பர் 15 அல்லது நாளை)",
                reply_en="What is the expected harvest date?",
                tool_used="update_form_field",
                category="B",
                navigation=nav,
                form_patch=draft,
            )

        # All required fields present -> read back and request explicit Category C confirmation
        session["pending_confirmation"] = {
            "tool": "create_harvest_listing",
            "payload": dict(draft),
        }
        crop_ta = draft.get("crop_name_ta") or draft["crop_name"]
        qty_txt = draft.get("quantity_display") or f"{draft['quantity_kg']} கிலோ"
        dt_txt = draft["expected_harvest_date"]
        loc_txt = draft.get("harvest_location") or "Village Farm"
        return self._result(
            session,
            reply_ta=f"பயிர்: {crop_ta}. அளவு: {qty_txt}. அறுவடை தேதி: {dt_txt}. இடம்: {loc_txt}. இந்தப் பதிவை உருவாக்கவா? ('ஆமாம்' அல்லது 'உறுதி' எனக் கூறவும்)",
            reply_en=f"Summary — Crop: {draft['crop_name']}, Quantity: {draft['quantity_kg']} kg, Harvest Date: {dt_txt}, Location: {loc_txt}. Shall I create this listing?",
            tool_used="create_harvest_listing",
            category="C",
            navigation=nav,
            form_patch=draft,
            requires_confirmation=True,
        )

    def _prepare_callback_request(
        self, user: User, session: Dict[str, Any], text: str, farmer_id: Optional[int]
    ) -> Dict[str, Any]:
        check_tool_permission("request_fpo_callback", user.role)
        farmer = self._resolve_farmer(user, farmer_id)
        session["pending_confirmation"] = {
            "tool": "request_fpo_callback",
            "payload": {
                "phone": farmer.phone if farmer else user.phone,
                "farmer_id": farmer.id if farmer else None,
                "reason": text[:200],
            },
        }
        return self._result(
            session,
            reply_ta="FPO அதிகாரியிடமிருந்து திரும்ப அழைப்பு (Callback) கோரிக்கை பதிவு செய்யவா? ('ஆமாம்' எனக் கூறவும்)",
            reply_en="Shall I register an FPO callback request for you?",
            tool_used="request_fpo_callback",
            category="C",
            requires_confirmation=True,
        )

    def _prepare_support_case(
        self, user: User, session: Dict[str, Any], text: str, farmer_id: Optional[int]
    ) -> Dict[str, Any]:
        check_tool_permission("create_support_request", user.role)
        farmer = self._resolve_farmer(user, farmer_id)
        if not farmer:
            return self._result(session, "விவசாயி விவரம் கிடைக்கவில்லை.", "Farmer profile not found.", status="error")
        crop_hit = detect_crop(text)
        session["pending_confirmation"] = {
            "tool": "create_support_request",
            "payload": {
                "farmer_id": farmer.id,
                "crop_name": crop_hit["crop_name"] if crop_hit else "General",
                "issue_summary": text[:220],
            },
        }
        return self._result(
            session,
            reply_ta="இந்த உதவி வழக்கை (Support Case) FPO மற்றும் நிபுணர் பார்வைக்கு பதிவு செய்யவா?",
            reply_en="Shall I create this support case for FPO & expert review?",
            tool_used="create_support_request",
            category="C",
            requires_confirmation=True,
        )

    def _execute_pending_confirmation(
        self, user: User, session: Dict[str, Any], channel: str
    ) -> Dict[str, Any]:
        pending = session.get("pending_confirmation")
        if not pending:
            return self._result(session, "உறுதிப்படுத்த செயல் எதுவும் இல்லை.", "No pending action to confirm.")

        tool = pending["tool"]
        payload = pending["payload"]
        check_tool_permission(tool, user.role)

        if tool == "create_harvest_listing":
            # Idempotency check using notes marker
            idem = payload.get("idempotency_key")
            existing = (
                self.db.query(HarvestListing)
                .filter(HarvestListing.farmer_id == payload["farmer_id"], HarvestListing.notes.contains(idem))
                .first()
                if idem
                else None
            )
            if existing:
                session["pending_confirmation"] = None
                session["active_form"] = None
                return self._result(
                    session,
                    reply_ta=f"இந்த விற்பனைப் பதிவு ஏற்கனவே உருவாக்கப்பட்டது ({existing.listing_code}).",
                    reply_en=f"Listing already created ({existing.listing_code}).",
                    tool_used=tool,
                    category="C",
                    data={"listing_code": existing.listing_code, "id": existing.id},
                )

            crop_row = (
                self.db.query(Crop)
                .filter(Crop.farmer_id == payload["farmer_id"], Crop.crop_name.ilike(payload["crop_name"]))
                .first()
            )
            listing = HarvestListing(
                listing_code=f"HST-{datetime.now().year}-{uuid.uuid4().hex[:6].upper()}",
                farmer_id=payload["farmer_id"],
                farm_id=payload.get("farm_id"),
                crop_id=crop_row.id if crop_row else None,
                crop_name=payload["crop_name"],
                crop_name_ta=payload.get("crop_name_ta"),
                quality_grade="A",
                expected_harvest_date=payload["expected_harvest_date"],
                harvest_location=payload.get("harvest_location") or "Village Farm",
                district=payload.get("district") or "Thanjavur",
                total_available_kg=float(payload["quantity_kg"]),
                booked_quantity_kg=0.0,
                remaining_quantity_kg=float(payload["quantity_kg"]),
                expected_price_per_kg=float(payload.get("expected_price_per_kg") or 25.0),
                listing_status="open",
                notes=f"Created via Global JARVIS ({channel}) [{idem}]",
            )
            self.db.add(listing)
            self.db.commit()
            self.db.refresh(listing)
            _write_audit(self.db, "harvest_listing", listing.id, "jarvis_create", user, {"code": listing.listing_code, "channel": channel})
            session["pending_confirmation"] = None
            session["active_form"] = None
            session["selected_record"] = {"type": "harvest_listing", "id": listing.id, "code": listing.listing_code}
            return self._result(
                session,
                reply_ta=f"வெற்றி! உங்கள் {listing.crop_name_ta or listing.crop_name} விற்பனைப் பதிவு ({int(listing.total_available_kg)} கிலோ) உருவாக்கப்பட்டது. குறியீடு: {listing.listing_code}.",
                reply_en=f"Created {listing.crop_name} listing ({int(listing.total_available_kg)} kg) with code {listing.listing_code}.",
                tool_used=tool,
                category="C",
                navigation={"path": "/farmer/market?tab=available", "tab": "available"},
                form_patch={"submitted": True, "listing_code": listing.listing_code},
                data={"id": listing.id, "listing_code": listing.listing_code, "total_available_kg": listing.total_available_kg},
            )

        if tool == "request_fpo_callback":
            cb = create_callback_request(
                self.db,
                caller_phone=payload.get("phone") or user.phone,
                source_channel=channel,
                reason=payload.get("reason") or "Voice JARVIS callback request",
            )
            _write_audit(self.db, "callback_request", cb.id, "jarvis_create", user, {"code": cb.request_code})
            session["pending_confirmation"] = None
            return self._result(
                session,
                reply_ta=f"FPO திரும்ப அழைப்பு கோரிக்கை பதிவு செய்யப்பட்டது ({cb.request_code}).",
                reply_en=f"FPO callback request registered ({cb.request_code}).",
                tool_used=tool,
                category="C",
                data={"request_code": cb.request_code, "status": cb.status},
            )

        if tool == "create_support_request":
            summary_txt = payload.get("issue_summary") or "Voice JARVIS support request"
            case = SupportCase(
                case_code=f"CASE-{datetime.now().year}-{uuid.uuid4().hex[:5].upper()}",
                farmer_id=payload["farmer_id"],
                crop_name=payload.get("crop_name") or "General",
                problem_title=summary_txt[:200],
                original_message=summary_txt,
                normalized_summary=f"Created via Global JARVIS ({channel}): {summary_txt}",
                priority="medium",
                status="New",
            )
            self.db.add(case)
            self.db.commit()
            self.db.refresh(case)
            _write_audit(self.db, "support_case", case.id, "jarvis_create", user, {"code": case.case_code})
            session["pending_confirmation"] = None
            return self._result(
                session,
                reply_ta=f"உதவி வழக்கு பதிவு செய்யப்பட்டது ({case.case_code}). FPO மற்றும் நிபுணர் விரைவில் உதவுவார்கள்.",
                reply_en=f"Support case created ({case.case_code}).",
                tool_used=tool,
                category="C",
                data={"case_code": case.case_code, "status": case.status},
            )

        session["pending_confirmation"] = None
        return self._result(session, "செயல் முடிந்தது.", "Completed.")

    # --- Read-Only Category A Handlers ---
    def _handle_get_farms(self, user: User, session: Dict[str, Any], farmer_id: Optional[int]) -> Dict[str, Any]:
        check_tool_permission("get_farm_details", user.role)
        farmer = self._resolve_farmer(user, farmer_id)
        if not farmer:
            return self._result(session, "பண்ணை விவரம் இல்லை.", "No farmer profile found.")
        farms = self.db.query(Farm).filter(Farm.farmer_id == farmer.id).all()
        if not farms:
            return self._result(session, "பதிவு செய்யப்பட்ட பண்ணைகள் இல்லை.", "No farms registered yet.", tool_used="get_farm_details")
        summary = ", ".join(f"{f.farm_name} ({f.total_area_acres} ஏக்கர், {f.village})" for f in farms[:3])
        return self._result(
            session,
            reply_ta=f"உங்கள் பண்ணைகள் ({len(farms)}): {summary}.",
            reply_en=f"You have {len(farms)} farm(s): {summary}.",
            tool_used="get_farm_details",
            navigation={"path": "/farmer/farm"} if user.role == "farmer" else None,
            data=[{"id": f.id, "farm_name": f.farm_name, "village": f.village, "district": f.district, "total_area_acres": f.total_area_acres} for f in farms],
        )

    def _handle_get_crops(self, user: User, session: Dict[str, Any], farmer_id: Optional[int]) -> Dict[str, Any]:
        check_tool_permission("get_crop_records", user.role)
        farmer = self._resolve_farmer(user, farmer_id)
        if not farmer:
            return self._result(session, "விவசாயி விவரம் இல்லை.", "Farmer not found.")
        crops = self.db.query(Crop).filter(Crop.farmer_id == farmer.id).all()
        if not crops:
            return self._result(session, "பயிர் பதிவுகள் இன்னும் இல்லை.", "No crops recorded yet.", tool_used="get_crop_records")
        summary = ", ".join(f"{c.crop_name_ta or c.crop_name} ({c.area_acres} ஏக்கர், {c.crop_stage})" for c in crops[:4])
        return self._result(
            session,
            reply_ta=f"உங்கள் பயிர் விவரங்கள் ({len(crops)}): {summary}.",
            reply_en=f"You have {len(crops)} crop(s): {summary}.",
            tool_used="get_crop_records",
            data=[{"id": c.id, "crop_name": c.crop_name, "variety": c.variety, "area_acres": c.area_acres, "crop_stage": c.crop_stage} for c in crops],
        )

    def _handle_search_listings(self, user: User, session: Dict[str, Any], text: str, farmer_id: Optional[int]) -> Dict[str, Any]:
        check_tool_permission("search_harvest_listings", user.role)
        farmer = self._resolve_farmer(user, farmer_id)
        q = self.db.query(HarvestListing)
        if user.role == "farmer" and farmer:
            q = q.filter(HarvestListing.farmer_id == farmer.id)
        crop_hit = detect_crop(text)
        if crop_hit:
            q = q.filter(HarvestListing.crop_name.ilike(f"%{crop_hit['crop_name']}%"))
        rows = q.order_by(HarvestListing.id.desc()).limit(5).all()
        if not rows:
            return self._result(session, "விற்பனைப் பதிவுகள் எதுவும் இல்லை.", "No harvest listings found.", tool_used="search_harvest_listings", data=[])
        first = rows[0]
        return self._result(
            session,
            reply_ta=f"{len(rows)} விற்பனைப் பதிவு(கள்) உள்ளன. சமீபத்தியது: {first.crop_name_ta or first.crop_name} ({int(first.total_available_kg)} கிலோ), நிலை: {first.listing_status} ({first.listing_code}).",
            reply_en=f"Found {len(rows)} listing(s). Latest: {first.crop_name} ({int(first.total_available_kg)} kg), status: {first.listing_status} ({first.listing_code}).",
            tool_used="search_harvest_listings",
            data=[{"id": r.id, "listing_code": r.listing_code, "crop_name": r.crop_name, "total_available_kg": r.total_available_kg, "listing_status": r.listing_status} for r in rows],
        )

    def _handle_search_buyer_requirements(self, user: User, session: Dict[str, Any], text: str) -> Dict[str, Any]:
        check_tool_permission("search_buyer_requirements", user.role)
        q = self.db.query(BuyerRequirement).filter(BuyerRequirement.connection_status == "open")
        crop_hit = detect_crop(text)
        if crop_hit:
            q = q.filter(BuyerRequirement.crop_name.ilike(f"%{crop_hit['crop_name']}%"))
        rows = q.order_by(BuyerRequirement.id.desc()).limit(5).all()
        if not rows:
            return self._result(session, "தற்போது பொருந்தும் வாங்குபவர் தேவைகள் இல்லை.", "No matching open buyer requirements found.", tool_used="search_buyer_requirements", data=[])
        summary = "; ".join(f"{r.crop_name} {int(r.quantity_kg)} கிலோ @ ₹{r.buyer_offer_price_per_kg}/kg ({r.delivery_location})" for r in rows[:3])
        return self._result(
            session,
            reply_ta=f"{len(rows)} வாங்குபவர் தேவைகள் உள்ளன: {summary}.",
            reply_en=f"Found {len(rows)} open buyer requirement(s): {summary}.",
            tool_used="search_buyer_requirements",
            data=[{"id": r.id, "crop_name": r.crop_name, "quantity_kg": r.quantity_kg, "buyer_offer_price_per_kg": r.buyer_offer_price_per_kg, "delivery_location": r.delivery_location} for r in rows],
        )

    def _handle_get_orders(self, user: User, session: Dict[str, Any], farmer_id: Optional[int]) -> Dict[str, Any]:
        check_tool_permission("get_orders", user.role)
        farmer = self._resolve_farmer(user, farmer_id)
        q = self.db.query(Order)
        if user.role == "farmer" and farmer:
            q = q.filter(Order.farmer_id == farmer.id)
        rows = q.order_by(Order.id.asc()).limit(10).all()
        serialized = [
            {
                "id": o.id,
                "order_code": o.order_code,
                "crop_name": o.crop_name,
                "quantity_kg": o.quantity_kg,
                "total_amount": o.total_amount,
                "order_status": o.order_status,
                "transport_status": o.transport_status,
            }
            for o in rows
        ]
        session["last_results_type"] = "orders"
        session["last_results"] = serialized
        if not serialized:
            return self._result(session, "உங்களுக்கு தற்போது ஆர்டர்கள் இல்லை.", "No orders found.", tool_used="get_orders", data=[])
        return self._result(
            session,
            reply_ta=f"உங்களுக்கு {len(serialized)} ஆர்டர்கள் உள்ளன. முதல் ஆர்டர்: {serialized[0]['order_code']} ({serialized[0]['crop_name']}, நிலை: {serialized[0]['order_status']}).",
            reply_en=f"You have {len(serialized)} order(s). First order: {serialized[0]['order_code']} ({serialized[0]['crop_name']}, status: {serialized[0]['order_status']}).",
            tool_used="get_orders",
            data=serialized,
        )

    def _handle_order_followup(
        self, user: User, session: Dict[str, Any], text: str, farmer_id: Optional[int]
    ) -> Dict[str, Any]:
        lowered = text.lower()
        if session.get("last_results_type") != "orders" or not session.get("last_results"):
            self._handle_get_orders(user, session, farmer_id)

        orders_list = session.get("last_results") or []
        if not orders_list:
            return self._result(session, "ஆர்டர்கள் எதுவும் கிடைக்கவில்லை.", "No orders available.", tool_used="get_order_status")

        idx = detect_ordinal_index(text)
        if idx is not None and idx < len(orders_list):
            session["selected_record"] = {"type": "order", **orders_list[idx]}
        elif not session.get("selected_record") or session["selected_record"].get("type") != "order":
            session["selected_record"] = {"type": "order", **orders_list[0]}

        sel = session["selected_record"]
        if "payment" in lowered or "பணம்" in text:
            check_tool_permission("get_payment_status", user.role)
            pay = self.db.query(Payment).filter(Payment.order_id == sel["id"]).first()
            if not pay:
                return self._result(
                    session,
                    reply_ta=f"ஆர்டர் {sel['order_code']} க்கான கட்டணப் பதிவு இன்னும் இல்லை (மொத்தம் ₹{sel['total_amount']}).",
                    reply_en=f"No payment record yet for order {sel['order_code']} (Total ₹{sel['total_amount']}).",
                    tool_used="get_payment_status",
                    data=sel,
                )
            return self._result(
                session,
                reply_ta=f"ஆர்டர் {sel['order_code']} கட்டண நிலை: {pay.payment_status} (Tracking-only). செலுத்தியது: ₹{pay.paid_amount}, நிலுவை: ₹{pay.pending_amount}.",
                reply_en=f"Order {sel['order_code']} payment status: {pay.payment_status} (Tracking-only). Paid: ₹{pay.paid_amount}, Pending: ₹{pay.pending_amount}.",
                tool_used="get_payment_status",
                data={"order_code": sel["order_code"], "payment_status": pay.payment_status, "paid_amount": pay.paid_amount, "pending_amount": pay.pending_amount},
            )

        check_tool_permission("get_order_status", user.role)
        return self._result(
            session,
            reply_ta=f"ஆர்டர் {sel['order_code']}: {sel['crop_name']} ({int(sel['quantity_kg'])} கிலோ), நிலை: {sel['order_status']}, போக்குவரத்து: {sel['transport_status']}.",
            reply_en=f"Order {sel['order_code']}: {sel['crop_name']} ({int(sel['quantity_kg'])} kg), status: {sel['order_status']}, transport: {sel['transport_status']}.",
            tool_used="get_order_status",
            navigation={"path": "/farmer/orders"} if user.role == "farmer" else None,
            data=sel,
        )

    def _handle_get_payments(
        self,
        user: User,
        session: Dict[str, Any],
        farmer_id: Optional[int],
        filter_mode: str = "all",
        conversational: bool = False,
    ) -> Dict[str, Any]:
        check_tool_permission("get_payment_status", user.role)
        farmer = self._resolve_farmer(user, farmer_id)
        q = self.db.query(Payment)
        if user.role == "farmer" and farmer:
            q = q.filter(Payment.farmer_id == farmer.id)
        rows = q.all()
        paid = round(sum(p.paid_amount for p in rows), 2)
        pending = round(sum(p.pending_amount for p in rows), 2)
        pending_rows = [p for p in rows if p.pending_amount > 0]

        if filter_mode == "pending":
            reply_ta = f"நிலுவையில் உள்ள கட்டணம் (Tracking-only): ₹{pending} ({len(pending_rows)} பதிவுகள்)."
            reply_en = f"Pending payment (Tracking-only): ₹{pending} across {len(pending_rows)} record(s)."
        elif filter_mode == "paid":
            reply_ta = f"இதுவரை பெற்ற கட்டணம் (Tracking-only): ₹{paid}."
            reply_en = f"Paid amount (Tracking-only): ₹{paid}."
        else:
            reply_ta = f"கட்டண விவரம் (Tracking-only): மொத்தம் பெற்றது ₹{paid}, நிலுவையில் உள்ளது ₹{pending}."
            reply_en = f"Payment summary (Tracking-only): Paid ₹{paid}, Pending ₹{pending}."

        if conversational:
            notes = next((p.notes for p in pending_rows if p.notes), None)
            if notes:
                reply_ta += f" பதிவு குறிப்பு: {notes}."
                reply_en += f" Recorded note: {notes}."
            else:
                reply_ta += " தாமதத்திற்கான குறிப்பிட்ட காரணம் பதிவில் குறிப்பிடப்படவில்லை."
                reply_en += " The payment ledger does not specify a delay reason."

        return self._result(
            session,
            reply_ta=reply_ta,
            reply_en=reply_en,
            tool_used="get_payment_status",
            data={
                "paid_amount": paid,
                "pending_amount": pending,
                "pending_count": len(pending_rows),
                "count": len(rows),
                "filter_mode": filter_mode,
                "provider_mode": "tracking_only",
            },
        )

    def _handle_get_market_prices(self, user: User, session: Dict[str, Any], text: str) -> Dict[str, Any]:
        check_tool_permission("get_market_prices", user.role)
        crop_hit = detect_crop(text)
        crop_name = crop_hit["crop_name"] if crop_hit else "Paddy"
        reqs = (
            self.db.query(BuyerRequirement)
            .filter(BuyerRequirement.crop_name.ilike(f"%{crop_name}%"))
            .order_by(BuyerRequirement.id.desc())
            .limit(3)
            .all()
        )
        offer = reqs[0].buyer_offer_price_per_kg if reqs else None
        ref_price = (reqs[0].reference_market_price_per_kg if reqs and reqs[0].reference_market_price_per_kg else (crop_hit["default_price_per_kg"] if crop_hit else 25.0))
        return self._result(
            session,
            reply_ta=f"{crop_name} சந்தை குறிப்பு விலை: ₹{ref_price}/கிலோ" + (f", வாங்குபவர் சலுகை: ₹{offer}/கிலோ." if offer else "."),
            reply_en=f"{crop_name} Reference price: ₹{ref_price}/kg" + (f", Buyer offer: ₹{offer}/kg." if offer else "."),
            tool_used="get_market_prices",
            data={"crop_name": crop_name, "reference_price_per_kg": ref_price, "buyer_offer_price_per_kg": offer},
        )

    def _handle_farm_memory(
        self, user: User, session: Dict[str, Any], text: str, farmer_id: Optional[int]
    ) -> Dict[str, Any]:
        check_tool_permission("retrieve_farm_memory", user.role)
        farmer = self._resolve_farmer(user, farmer_id)
        if not farmer:
            return self._result(session, "விவசாயி விவரம் இல்லை.", "Farmer not found.")
        ctx = FarmMemoryService(self.db).retrieve_relevant_context(farmer.id, query=text)
        notes = ctx.get("notes") or []
        return self._result(
            session,
            reply_ta=f"உங்கள் பண்ணை நினைவகத்தில் {len(notes)} முக்கிய குறிப்புகள் உள்ளன.",
            reply_en=f"Retrieved {len(notes)} permanent Farm Memory note(s).",
            tool_used="retrieve_farm_memory",
            data=ctx,
        )
