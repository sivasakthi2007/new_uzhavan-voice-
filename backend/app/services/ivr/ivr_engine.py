"""Stateful Tamil/English DTMF Voice IVR Engine integrated with shared UZHAVAN360 business workflows."""
import json
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import (
    AuditLog,
    BuyerRequirement,
    Crop,
    Farm,
    Farmer,
    FpoOfficer,
    HarvestListing,
    HarvestRecord,
    IvrCallSession,
    IvrInteractionLog,
    LocalSupportContact,
    LogisticsUpdate,
    Order,
    Payment,
    PreOrderBooking,
    SupportCase,
    CaseUpdate,
)
from app.services.ivr.identity_service import lookup_caller, mask_phone, normalize_phone, verify_user_ivr_pin
from app.services.notifications.sms_service import send_templated_sms
from app.services.telephony.provider import create_callback_request

CROP_MENU_CATALOG = {
    "1": {
        "crop_name": "Paddy",
        "crop_name_ta": "நெல்",
        "variety": "ADT-43",
        "agmarknet_ref": 24.0,
        "kg_per_unit": 50.0,
        "unit_ta": "மூட்டை (50 கிலோ/மூட்டை)",
        "unit_en": "bags (50 kg/bag)",
    },
    "2": {
        "crop_name": "Banana",
        "crop_name_ta": "வாழை",
        "variety": "Poovan",
        "agmarknet_ref": 32.0,
        "kg_per_unit": 20.0,
        "unit_ta": "தார்/கூடை (20 கிலோ/அலகு)",
        "unit_en": "bunches (20 kg/unit)",
    },
    "3": {
        "crop_name": "Coconut",
        "crop_name_ta": "தேங்காய்",
        "variety": "Tall Pollachi",
        "agmarknet_ref": 29.0,
        "kg_per_unit": 50.0,
        "unit_ta": "மூட்டை (50 கிலோ/மூட்டை)",
        "unit_en": "bags (50 kg/bag)",
    },
    "4": {
        "crop_name": "Tomato",
        "crop_name_ta": "தக்காளி",
        "variety": "PKM-1",
        "agmarknet_ref": 26.0,
        "kg_per_unit": 25.0,
        "unit_ta": "பெட்டி (25 கிலோ/பெட்டி)",
        "unit_en": "crates (25 kg/crate)",
    },
    "5": {
        "crop_name": "Turmeric",
        "crop_name_ta": "மஞ்சள்",
        "variety": "Erode Local",
        "agmarknet_ref": 118.0,
        "kg_per_unit": 50.0,
        "unit_ta": "மூட்டை (50 கிலோ/மூட்டை)",
        "unit_en": "bags (50 kg/bag)",
    },
    "6": {
        "crop_name": "Onion",
        "crop_name_ta": "வெங்காயம்",
        "variety": "Bellary Small",
        "agmarknet_ref": 34.0,
        "kg_per_unit": 50.0,
        "unit_ta": "மூட்டை (50 கிலோ/மூட்டை)",
        "unit_en": "bags (50 kg/bag)",
    },
}

HARVEST_WINDOW_MAP = {
    "1": {"days": 0, "label_ta": "அறுவடைக்குத் தயார் (இன்று)", "label_en": "Ready now (today)"},
    "2": {"days": 7, "label_ta": "7 நாட்களில் அறுவடை", "label_en": "In 7 days"},
    "3": {"days": 15, "label_ta": "15 நாட்களில் அறுவடை", "label_en": "In 15 days"},
    "4": {"days": 30, "label_ta": "30 நாட்களில் அறுவடை", "label_en": "In 30 days"},
}

EXPERT_ISSUE_MAP = {
    "1": ("Yellowing or Leaf Blight", "இலை மஞ்சள் / கருகல் நோய்"),
    "2": ("Pest or Stem Borer Attack", "பூச்சி / தண்டு துளைப்பான் தாக்குதல்"),
    "3": ("Wilting or Irrigation Issue", "பயிர் வாடல் / பாசன பிரச்சனை"),
    "4": ("Soil Nutrition & Fertilizer Query", "மண் வளம் மற்றும் உர ஆலோசனை"),
}

MAIN_MENU_OPTIONS = [
    {"key": "1", "label_ta": "என் நிலம் மற்றும் பயிர்கள்", "label_en": "My Farm & Crops"},
    {"key": "2", "label_ta": "விளைபொருள் வாங்க", "label_en": "Buy Produce"},
    {"key": "3", "label_ta": "விளைபொருள் விற்க", "label_en": "Sell Produce / Harvest"},
    {"key": "4", "label_ta": "முன்பதிவு & வாங்குபவர் தேவை", "label_en": "Pre-Bookings & Buyer Needs"},
    {"key": "5", "label_ta": "ஆர்டர் & போக்குவரத்து நிலை", "label_en": "Orders & Delivery Status"},
    {"key": "6", "label_ta": "கட்டண விவரங்கள் (PIN தேவை)", "label_en": "Payments (PIN Protected)"},
    {"key": "7", "label_ta": "சந்தை விலை தகவல்", "label_en": "Market Price Reference"},
    {"key": "8", "label_ta": "FPO உதவி / திரும்ப அழைப்பு", "label_en": "FPO Support / Callback"},
    {"key": "9", "label_ta": "நிபுணர் பயிர் உதவி", "label_en": "Expert Crop Support"},
    {"key": "0", "label_ta": "மீண்டும் கேட்க", "label_en": "Repeat Current Menu"},
    {"key": "*", "label_ta": "முந்தைய மெனு", "label_en": "Previous Menu"},
    {"key": "#", "label_ta": "உறுதிப்படுத்துக", "label_en": "Confirm Action"},
]


def _main_menu_prompts(caller_label_ta: str = "", caller_label_en: str = "") -> Tuple[str, str]:
    prefix_ta = f"{caller_label_ta}. " if caller_label_ta else ""
    prefix_en = f"{caller_label_en}. " if caller_label_en else ""
    prompt_ta = (
        f"{prefix_ta}"
        "முதன்மை மெனு: "
        "1 - என் நிலம் & பயிர்கள், "
        "2 - விளைபொருள் வாங்க, "
        "3 - விளைபொருள் விற்க, "
        "4 - முன்பதிவு & வாங்குபவர் தேவை, "
        "5 - ஆர்டர் & போக்குவரத்து, "
        "6 - கட்டண விவரம், "
        "7 - சந்தை விலை தகவல், "
        "8 - FPO உதவி & உள்ளூர் தொடர்பு, "
        "9 - நிபுணர் பயிர் உதவி. "
        "0 - மீண்டும் கேட்க, * - பின் செல்ல."
    )
    prompt_en = (
        f"{prefix_en}"
        "Main Menu: "
        "1-My Farm, 2-Buy Produce, 3-Sell Produce, 4-Pre-Bookings, "
        "5-Orders & Delivery, 6-Payments (PIN), 7-Market Info, "
        "8-FPO Support/Callback, 9-Expert Support. 0-Repeat, *-Back."
    )
    return prompt_ta, prompt_en


def _load_state(session: IvrCallSession) -> Dict[str, Any]:
    try:
        return json.loads(session.state_data_json or "{}")
    except Exception:
        return {}


def _save_state(session: IvrCallSession, data: Dict[str, Any]) -> None:
    session.state_data_json = json.dumps(data, ensure_ascii=False)


def _crop_selection_prompts(action_ta: str, action_en: str) -> Tuple[str, str]:
    ta = (
        f"{action_ta}: பயிரைத் தேர்ந்தெடுக்கவும் — "
        "1: நெல் (Paddy), 2: வாழை (Banana), 3: தேங்காய் (Coconut), "
        "4: தக்காளி (Tomato), 5: மஞ்சள் (Turmeric), 6: வெங்காயம் (Onion). "
        "0: மீண்டும் கேட்க, *: முதன்மை மெனு."
    )
    en = (
        f"{action_en}: Choose crop — "
        "1: Paddy, 2: Banana, 3: Coconut, 4: Tomato, 5: Turmeric, 6: Onion. "
        "0: Repeat, *: Main menu."
    )
    return ta, en


def _log_turn(
    db: Session,
    session: IvrCallSession,
    dtmf_input: Optional[str],
    speech_transcript: Optional[str],
    prompt_ta: str,
    prompt_en: str,
    action_taken: str,
    linked_entity_type: Optional[str] = None,
    linked_entity_id: Optional[int] = None,
) -> None:
    prev_count = db.query(IvrInteractionLog).filter(IvrInteractionLog.session_id == session.id).count()
    session.last_prompt_ta = prompt_ta
    session.last_prompt_en = prompt_en
    session.last_activity_at = datetime.now(timezone.utc)
    db.add(
        IvrInteractionLog(
            session_id=session.id,
            turn_number=prev_count + 1,
            menu_state=session.current_menu,
            step_state=session.current_step,
            dtmf_input=dtmf_input,
            speech_transcript=speech_transcript,
            prompt_ta=prompt_ta,
            prompt_en=prompt_en,
            action_taken=action_taken,
            linked_entity_type=linked_entity_type,
            linked_entity_id=linked_entity_id,
            audio_mode="text_with_browser_tts_fallback",
        )
    )


def serialize_ivr_session(
    db: Session,
    session: IvrCallSession,
    options: Optional[List[Dict[str, str]]] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    identity = lookup_caller(db, session.caller_phone_normalized)
    logs = (
        db.query(IvrInteractionLog)
        .filter(IvrInteractionLog.session_id == session.id)
        .order_by(IvrInteractionLog.turn_number.asc())
        .all()
    )
    return {
        "session_code": session.session_code,
        "external_call_sid": session.external_call_sid,
        "provider_name": session.provider_name,
        "channel_mode": session.channel_mode,
        "caller_phone_masked": mask_phone(session.caller_phone_normalized),
        "caller_role": session.caller_role,
        "caller_name": identity["display_name"],
        "caller_tamil_name": identity["tamil_name"],
        "recognized": identity["recognized"],
        "is_authenticated": session.is_authenticated,
        "pin_verified": session.pin_verified,
        "language": session.language,
        "current_menu": session.current_menu,
        "current_step": session.current_step,
        "session_status": session.session_status,
        "prompt_ta": session.last_prompt_ta or "",
        "prompt_en": session.last_prompt_en or "",
        "menu_options": options if options is not None else MAIN_MENU_OPTIONS,
        "state_data": _load_state(session),
        "extra": extra or {},
        "history": [
            {
                "turn_number": l.turn_number,
                "menu_state": l.menu_state,
                "step_state": l.step_state,
                "dtmf_input": l.dtmf_input,
                "speech_transcript": l.speech_transcript,
                "prompt_ta": l.prompt_ta,
                "prompt_en": l.prompt_en,
                "action_taken": l.action_taken,
                "linked_entity_type": l.linked_entity_type,
                "linked_entity_id": l.linked_entity_id,
                "created_at": l.created_at.isoformat() if l.created_at else None,
            }
            for l in logs
        ],
        "started_at": session.started_at.isoformat() if session.started_at else None,
        "ended_at": session.ended_at.isoformat() if session.ended_at else None,
    }


def start_ivr_call(
    db: Session,
    caller_phone: str,
    called_number: Optional[str] = None,
    channel_mode: str = "simulator",
    language: str = "ta",
    external_call_sid: Optional[str] = None,
) -> Dict[str, Any]:
    """Initiate a stateful UZHAVAN360 IVR call session and return Tamil greeting + main menu."""
    settings = get_settings()
    norm_phone = normalize_phone(caller_phone)
    if not norm_phone:
        raise ValueError("Valid caller phone number is required.")

    identity = lookup_caller(db, norm_phone)
    code = f"IVR-{datetime.now(timezone.utc).year}-{secrets.token_hex(3).upper()}"

    if identity["recognized"]:
        hello_ta = (
            f"வணக்கம் {identity['tamil_name']}! உழவன் 360-க்கு வரவேற்கிறோம்"
        )
        hello_en = f"Vanakkam {identity['display_name']}! Welcome to UZHAVAN360"
    else:
        hello_ta = (
            "வணக்கம்! உழவன் 360-க்கு வரவேற்கிறோம். உங்கள் எண் பதிவு செய்யப்படவில்லை; "
            "சந்தை விலை அறிய 7-ஐ அழுத்தவும் அல்லது FPO திரும்ப அழைப்பிற்கு 8-ஐ அழுத்தவும்"
        )
        hello_en = (
            "Welcome to UZHAVAN360. Caller number is not registered yet; "
            "press 7 for Market Prices or 8 for FPO Callback assistance"
        )

    prompt_ta, prompt_en = _main_menu_prompts(hello_ta, hello_en)

    sess = IvrCallSession(
        session_code=code,
        external_call_sid=external_call_sid or f"SIM-{secrets.token_hex(4).upper()}",
        provider_name=settings.TELEPHONY_PROVIDER,
        caller_phone_raw=caller_phone,
        caller_phone_normalized=norm_phone,
        called_number=called_number or settings.TELEPHONY_HELPLINE_NUMBER,
        channel_mode=channel_mode,
        user_id=identity["user"].id if identity["user"] else None,
        farmer_id=identity["farmer"].id if identity["farmer"] else None,
        buyer_id=identity["buyer"].id if identity["buyer"] else None,
        fpo_officer_id=identity["assigned_fpo_officer"].id if identity["assigned_fpo_officer"] else None,
        caller_role=identity["caller_role"],
        language=language or identity["preferred_language"] or "ta",
        is_authenticated=identity["recognized"],
        pin_verified=False,
        current_menu="main_menu",
        current_step="root",
        state_data_json="{}",
        session_status="active",
        last_prompt_ta=prompt_ta,
        last_prompt_en=prompt_en,
        is_demo=False,
    )
    db.add(sess)
    db.flush()
    _log_turn(db, sess, None, None, prompt_ta, prompt_en, "call_started")
    db.commit()
    db.refresh(sess)
    return serialize_ivr_session(db, sess)


def end_ivr_call(db: Session, session_code: str, reason: str = "caller_hangup") -> Dict[str, Any]:
    sess = db.query(IvrCallSession).filter(IvrCallSession.session_code == session_code).first()
    if not sess:
        raise KeyError("IVR session not found")
    if sess.session_status == "active":
        sess.session_status = "completed"
        sess.ended_reason = reason
        sess.ended_at = datetime.now(timezone.utc)
        end_ta = "உழவன் 360 சேவையைப் பயன்படுத்தியமைக்கு நன்றி. வணக்கம்!"
        end_en = "Thank you for using UZHAVAN360. Goodbye!"
        _log_turn(db, sess, None, None, end_ta, end_en, f"call_ended:{reason}")
        db.commit()
        db.refresh(sess)
    return serialize_ivr_session(db, sess, options=[])


def _get_market_snapshot(db: Session, crop_info: Dict[str, Any]) -> Dict[str, Any]:
    crop_name = crop_info["crop_name"]
    listings = (
        db.query(HarvestListing)
        .filter(HarvestListing.crop_name.ilike(f"%{crop_name}%"), HarvestListing.remaining_quantity_kg > 0)
        .all()
    )
    reqs = (
        db.query(BuyerRequirement)
        .filter(BuyerRequirement.crop_name.ilike(f"%{crop_name}%"))
        .all()
    )
    orders = (
        db.query(Order)
        .filter(Order.crop_name.ilike(f"%{crop_name}%"))
        .order_by(Order.id.desc())
        .limit(5)
        .all()
    )
    ask_prices = [float(l.expected_price_per_kg) for l in listings if l.expected_price_per_kg]
    offer_prices = [float(r.buyer_offer_price_per_kg) for r in reqs if r.buyer_offer_price_per_kg]
    agreed_prices = [float(o.agreed_price_per_kg) for o in orders if o.agreed_price_per_kg]
    ref_price = crop_info["agmarknet_ref"]
    if listings and listings[0].reference_market_price_per_kg:
        ref_price = float(listings[0].reference_market_price_per_kg)

    return {
        "crop_name": crop_name,
        "crop_name_ta": crop_info["crop_name_ta"],
        "agmarknet_reference_price_per_kg": ref_price,
        "farmer_expected_min": min(ask_prices) if ask_prices else None,
        "farmer_expected_max": max(ask_prices) if ask_prices else None,
        "buyer_offer_min": min(offer_prices) if offer_prices else None,
        "buyer_offer_max": max(offer_prices) if offer_prices else None,
        "recent_agreed_avg": round(sum(agreed_prices) / len(agreed_prices), 2) if agreed_prices else None,
        "open_listings_count": len(listings),
        "open_requirements_count": len(reqs),
    }


def _require_pin_or_enter(
    db: Session,
    sess: IvrCallSession,
    identity: Dict[str, Any],
    target_menu: str,
    target_step: str = "root",
    pending_digit: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Return a PIN prompt response if session needs PIN before continuing; otherwise None."""
    user = identity.get("user")
    if not identity["recognized"]:
        ta = (
            "மன்னிக்கவும், உங்கள் தொலைபேசி எண் உழவன் 360-இல் பதிவு செய்யப்படவில்லை. "
            "FPO உதவியாளர் உங்களைத் தொடர்பு கொள்ள 8-ஐ அழுத்தவும்; சந்தை விலை அறிய 7-ஐ அழுத்தவும்."
        )
        en = (
            "Your phone number is not registered yet. Press 8 to request FPO callback registration, "
            "or press 7 for Market Prices."
        )
        sess.current_menu = "main_menu"
        sess.current_step = "root"
        _log_turn(db, sess, pending_digit, None, ta, en, "unregistered_blocked")
        db.commit()
        return serialize_ivr_session(db, sess)

    if user and user.ivr_pin_hash and not sess.pin_verified:
        state = _load_state(sess)
        state["after_pin"] = {
            "menu": target_menu,
            "step": target_step,
            "pending_digit": pending_digit,
        }
        _save_state(sess, state)
        sess.previous_menu = sess.current_menu
        sess.current_menu = "pin_auth"
        sess.current_step = "enter_pin"
        ta = (
            "பாதுகாப்பு சோதனை: உங்கள் 4 இலக்க உழவன் 360 PIN எண்ணை உள்ளிட்டு # அழுத்தவும் "
            "(டெமோ PIN: 1234). வங்கி/UPI PIN-ஐ ஒருபோதும் உள்ளிட வேண்டாம்."
        )
        en = (
            "Security check: Enter your 4-digit UZHAVAN360 IVR PIN (demo PIN: 1234). "
            "Never enter bank passwords or UPI PIN."
        )
        _log_turn(db, sess, pending_digit, None, ta, en, "pin_required")
        db.commit()
        return serialize_ivr_session(db, sess)
    return None


def _execute_sell_listing(db: Session, sess: IvrCallSession, state: Dict[str, Any]) -> Tuple[str, str, int, str]:
    crop_info = CROP_MENU_CATALOG[state["sell_crop_key"]]
    bags = float(state["sell_bags"])
    qty_kg = round(bags * crop_info["kg_per_unit"], 2)
    win = HARVEST_WINDOW_MAP[state["sell_window_key"]]
    expected_date = (datetime.now(timezone.utc) + timedelta(days=win["days"])).strftime("%Y-%m-%d")

    farmer = db.query(Farmer).filter(Farmer.id == sess.farmer_id).first()
    if not farmer:
        raise ValueError("Farmer profile missing for harvest listing creation.")

    # Reuse existing farm & active crop if present
    farm = db.query(Farm).filter(Farm.farmer_id == farmer.id).first()
    crop = (
        db.query(Crop)
        .filter(Crop.farmer_id == farmer.id, Crop.crop_name.ilike(f"%{crop_info['crop_name']}%"))
        .first()
    )

    # Idempotency guard per session submission
    if state.get("created_listing_code"):
        existing = (
            db.query(HarvestListing).filter(HarvestListing.listing_code == state["created_listing_code"]).first()
        )
        if existing:
            ta = f"ஏற்கனவே பதிவு செய்யப்பட்டது: {existing.listing_code} ({existing.crop_name_ta or existing.crop_name}, {existing.total_available_kg} கிலோ)."
            en = f"Already published: {existing.listing_code} ({existing.crop_name}, {existing.total_available_kg} kg)."
            return ta, en, existing.id, existing.listing_code

    code = f"HST-{datetime.now(timezone.utc).year}-{secrets.token_hex(3).upper()}"
    listing = HarvestListing(
        listing_code=code,
        farmer_id=farmer.id,
        farm_id=farm.id if farm else None,
        crop_id=crop.id if crop else None,
        crop_name=crop_info["crop_name"],
        crop_name_ta=crop_info["crop_name_ta"],
        variety=crop.variety if crop and crop.variety else crop_info["variety"],
        quality_grade="Grade A",
        expected_harvest_date=expected_date,
        harvest_location=farmer.village,
        district=farmer.district,
        total_available_kg=qty_kg,
        booked_quantity_kg=0.0,
        remaining_quantity_kg=qty_kg,
        reference_market_price_per_kg=crop_info["agmarknet_ref"],
        expected_price_per_kg=crop_info["agmarknet_ref"],
        listing_status="open",
        notes=f"Registered via Button Phone Voice IVR ({int(bags)} units / {qty_kg} kg, {win['label_en']}). Session {sess.session_code}.",
        is_demo=False,
    )
    db.add(listing)
    db.flush()

    db.add(
        AuditLog(
            entity_type="harvest_listing",
            entity_id=listing.id,
            action="created_via_ivr",
            actor_user_id=sess.user_id,
            actor_role=sess.caller_role,
            actor_name=farmer.full_name,
            details_json=json.dumps(
                {
                    "listing_code": code,
                    "session_code": sess.session_code,
                    "bags": bags,
                    "total_available_kg": qty_kg,
                },
                ensure_ascii=False,
            ),
        )
    )
    send_templated_sms(
        db,
        recipient_phone=sess.caller_phone_normalized,
        template_key="harvest_listing_created",
        language=sess.language,
        variables={
            "crop": crop_info["crop_name_ta"],
            "qty": int(qty_kg) if qty_kg.is_integer() else qty_kg,
            "code": code,
            "price": crop_info["agmarknet_ref"],
        },
        farmer_id=farmer.id,
        user_id=sess.user_id,
        related_entity_type="harvest_listing",
        related_entity_id=listing.id,
    )
    state["created_listing_code"] = code
    _save_state(sess, state)

    ta = (
        f"வெற்றி! உங்கள் {crop_info['crop_name_ta']} விற்பனைப் பதிவு ({int(bags)} மூட்டை / {int(qty_kg)} கிலோ) "
        f"சந்தையில் சேர்க்கப்பட்டது. குறியீடு: {code}. SMS அனுப்பப்பட்டது. முதன்மை மெனுவுக்கு * அழுத்தவும்."
    )
    en = (
        f"Success! Published {crop_info['crop_name']} ({int(bags)} units / {int(qty_kg)} kg) "
        f"to Market Connect. Listing code: {code}. SMS logged. Press * for Main Menu."
    )
    return ta, en, listing.id, code


def _enter_menu(
    db: Session,
    sess: IvrCallSession,
    identity: Dict[str, Any],
    digit: str,
) -> Dict[str, Any]:
    """Handle single-digit main menu selection 1..9 cleanly."""
    # Public / Low-Risk Menus (7 Market Info, 8 FPO Support) work immediately without PIN
    if digit == "7":
        sess.previous_menu = sess.current_menu
        sess.current_menu = "market_info"
        sess.current_step = "select_crop"
        ta, en = _crop_selection_prompts("சந்தை விலை அறிய", "Market Price Check")
        _log_turn(db, sess, digit, None, ta, en, "entered_market_info")
        db.commit()
        return serialize_ivr_session(db, sess)

    if digit == "8":
        sess.previous_menu = sess.current_menu
        sess.current_menu = "fpo_support"
        sess.current_step = "choose_action"
        ta = (
            "FPO உதவி & உள்ளூர் தொடர்பு: "
            "1 - FPO அதிகாரி திரும்ப அழைக்க கோர, "
            "2 - ஒதுக்கப்பட்ட FPO அதிகாரி பெயர் மற்றும் எண் கேட்க, "
            "3 - அருகிலுள்ள டிராக்டர்/பண்ணை உதவி எண்கள் கேட்க. "
            "0 - மீண்டும் கேட்க, * - முதன்மை மெனு."
        )
        en = (
            "FPO Support & Local Network: "
            "1 - Request FPO Callback, "
            "2 - Hear Assigned FPO Officer Phone, "
            "3 - Hear Verified Nearby Contacts. 0 - Repeat, * - Main Menu."
        )
        _log_turn(db, sess, digit, None, ta, en, "entered_fpo_support")
        db.commit()
        return serialize_ivr_session(db, sess)

    # All remaining workflows require registered caller + PIN check if PIN is configured
    pin_guard = _require_pin_or_enter(db, sess, identity, target_menu=f"menu_{digit}", target_step="entry", pending_digit=digit)
    if pin_guard is not None:
        return pin_guard

    farmer = identity["farmer"]
    buyer = identity["buyer"]

    if digit == "1":  # My Farm & Crops
        sess.previous_menu = "main_menu"
        sess.current_menu = "my_farm"
        sess.current_step = "summary"
        if not farmer:
            ta = "விவசாயி நிலப் பதிவுகள் விவசாயி கணக்கிற்கு மட்டுமே. * அழுத்தவும்."
            en = "Farm & crop details apply to farmer profiles. Press * for Main Menu."
            _log_turn(db, sess, digit, None, ta, en, "farm_non_farmer")
            db.commit()
            return serialize_ivr_session(db, sess)
        farms = db.query(Farm).filter(Farm.farmer_id == farmer.id).all()
        crops = db.query(Crop).filter(Crop.farmer_id == farmer.id).all()
        crop_list_ta = ", ".join([f"{c.crop_name_ta or c.crop_name} ({c.crop_stage}, {c.area_acres} ஏக்கர்)" for c in crops[:3]]) or "பயிர்கள் இல்லை"
        crop_list_en = ", ".join([f"{c.crop_name} ({c.crop_stage}, {c.area_acres} ac)" for c in crops[:3]]) or "No crops recorded"
        ta = (
            f"என் நிலம்: {len(farms)} பண்ணை ({farmer.village}, {farmer.district}). "
            f"பயிர்கள் ({len(crops)}): {crop_list_ta}. "
            "புதிய பயிர் சேர்க்க 1-ஐ அழுத்தவும், அறுவடை விற்பனை செய்ய 3-ஐ அழுத்தவும், * - முதன்மை மெனு."
        )
        en = (
            f"My Farm: {len(farms)} farm(s) in {farmer.village}. Crops ({len(crops)}): {crop_list_en}. "
            "Press 1 to add crop, 3 to sell harvest, * for Main Menu."
        )
        _log_turn(db, sess, digit, None, ta, en, "viewed_my_farm")
        db.commit()
        return serialize_ivr_session(db, sess)

    if digit == "2":  # Buy Produce
        sess.previous_menu = "main_menu"
        sess.current_menu = "buy_produce"
        sess.current_step = "list_listings"
        open_listings = (
            db.query(HarvestListing)
            .filter(HarvestListing.remaining_quantity_kg > 0, HarvestListing.listing_status != "cancelled")
            .order_by(HarvestListing.id.desc())
            .limit(3)
            .all()
        )
        if not open_listings:
            ta = "தற்போது திறந்த விற்பனைப் பட்டியல்கள் இல்லை. * - முதன்மை மெனு."
            en = "No open harvest listings currently available. Press * for Main Menu."
            _log_turn(db, sess, digit, None, ta, en, "no_open_listings")
            db.commit()
            return serialize_ivr_session(db, sess)
        state = _load_state(sess)
        state["top_listing_id"] = open_listings[0].id
        _save_state(sess, state)
        summary_ta = "; ".join(
            [f"{i+1}) {l.crop_name_ta or l.crop_name} {int(l.remaining_quantity_kg)} கிலோ ₹{l.expected_price_per_kg}/கிலோ ({l.district})" for i, l in enumerate(open_listings)]
        )
        summary_en = "; ".join(
            [f"{i+1}) {l.crop_name} {int(l.remaining_quantity_kg)} kg at Rs {l.expected_price_per_kg}/kg ({l.district})" for i, l in enumerate(open_listings)]
        )
        extra_ta = "முதல் பட்டியலுக்கு முன்பதிவு கோரிக்கை அனுப்ப 1-ஐ அழுத்தவும்." if buyer else "வாங்குவதற்கு FPOcallback கோர 1-ஐ அழுத்தவும்."
        extra_en = "Press 1 to place pre-order for #1." if buyer else "Press 1 to request FPO buying assistance."
        ta = f"விற்பனைக்கு உள்ள விளைபொருட்கள்: {summary_ta}. {extra_ta} * - முதன்மை மெனு."
        en = f"Available Produce: {summary_en}. {extra_en} * - Main Menu."
        _log_turn(db, sess, digit, None, ta, en, "listed_open_produce")
        db.commit()
        return serialize_ivr_session(db, sess)

    if digit == "3":  # Sell Produce
        if not farmer:
            sess.current_menu = "main_menu"
            sess.current_step = "root"
            ta = "விளைபொருள் விற்பனைப் பதிவு விவசாயிகளுக்கு மட்டுமே. * அழுத்தவும்."
            en = "Sell Produce is available for registered farmer accounts. Press * for Main Menu."
            _log_turn(db, sess, digit, None, ta, en, "sell_blocked_non_farmer")
            db.commit()
            return serialize_ivr_session(db, sess)
        sess.previous_menu = "main_menu"
        sess.current_menu = "sell_produce"
        sess.current_step = "select_crop"
        state = _load_state(sess)
        state.pop("created_listing_code", None)
        _save_state(sess, state)
        ta, en = _crop_selection_prompts("விளைபொருள் விற்பனை", "Sell Produce")
        _log_turn(db, sess, digit, None, ta, en, "entered_sell_produce")
        db.commit()
        return serialize_ivr_session(db, sess)

    if digit == "4":  # Pre-Bookings & Buyer Requirements
        sess.previous_menu = "main_menu"
        sess.current_menu = "pre_bookings"
        sess.current_step = "summary"
        reqs = db.query(BuyerRequirement).order_by(BuyerRequirement.id.desc()).limit(3).all()
        bookings_q = db.query(PreOrderBooking)
        if farmer:
            bookings_q = bookings_q.filter(PreOrderBooking.farmer_id == farmer.id)
        elif buyer:
            bookings_q = bookings_q.filter(PreOrderBooking.buyer_id == buyer.id)
        bookings = bookings_q.order_by(PreOrderBooking.id.desc()).limit(3).all()

        state = _load_state(sess)
        actionable = next((b for b in bookings if b.booking_status in {"requested", "negotiating"}), None)
        if actionable:
            state["pending_booking_id"] = actionable.id
        _save_state(sess, state)

        req_ta = ", ".join([f"{r.crop_name} {int(r.quantity_kg)} கிலோ (சலுகை ₹{r.buyer_offer_price_per_kg}/கிலோ)" for r in reqs[:2]]) or "தற்போது இல்லை"
        bk_ta = (
            f"சமீபத்திய முன்பதிவு {actionable.booking_code}: {int(actionable.requested_quantity_kg)} கிலோ ₹{actionable.current_offer_price_per_kg}/கிலோ ({actionable.booking_status}). உறுதிப்படுத்த # அழுத்தவும்."
            if actionable
            else f"மொத்த முன்பதிவுகள்: {len(bookings)}."
        )
        ta = f"வாங்குபவர் தேவைகள்: {req_ta}. {bk_ta} * - முதன்மை மெனு."
        en = f"Buyer Requirements: {len(reqs)} open. Pre-orders: {len(bookings)}. " + (
            f"Latest pending {actionable.booking_code} ({actionable.booking_status}); press # to confirm." if actionable else "Press * for Main Menu."
        )
        _log_turn(db, sess, digit, None, ta, en, "viewed_pre_bookings")
        db.commit()
        return serialize_ivr_session(db, sess)

    if digit == "5":  # Orders & Delivery
        sess.previous_menu = "main_menu"
        sess.current_menu = "orders"
        sess.current_step = "summary"
        oq = db.query(Order)
        if farmer:
            oq = oq.filter(Order.farmer_id == farmer.id)
        elif buyer:
            oq = oq.filter(Order.buyer_id == buyer.id)
        orders = oq.order_by(Order.id.desc()).limit(3).all()
        if not orders:
            ta = "உங்களுக்கான ஆர்டர்கள் எதுவும் இல்லை. * - முதன்மை மெனு."
            en = "No active orders found for your account. Press * for Main Menu."
            _log_turn(db, sess, digit, None, ta, en, "no_orders")
            db.commit()
            return serialize_ivr_session(db, sess)
        latest = orders[0]
        lu = db.query(LogisticsUpdate).filter(LogisticsUpdate.order_id == latest.id).order_by(LogisticsUpdate.id.desc()).first()
        loc_note = f" கடைசி இடம்: {lu.location}." if lu else ""
        ta = (
            f"மொத்த ஆர்டர்கள்: {len(orders)}. சமீபத்திய ஆர்டர் {latest.order_code}: "
            f"{latest.crop_name} {int(latest.quantity_kg)} கிலோ, விலை ₹{latest.agreed_price_per_kg}/கிலோ, "
            f"நிலை: {latest.order_status}, போக்குவரத்து: {latest.transport_status}.{loc_note} * - முதன்மை மெனு."
        )
        en = (
            f"Orders ({len(orders)}): Latest {latest.order_code} ({latest.crop_name}, {int(latest.quantity_kg)} kg at Rs {latest.agreed_price_per_kg}/kg), "
            f"Status: {latest.order_status}, Transport: {latest.transport_status}. Press * for Main Menu."
        )
        _log_turn(db, sess, digit, None, ta, en, "viewed_orders", "order", latest.id)
        db.commit()
        return serialize_ivr_session(db, sess)

    if digit == "6":  # Payments (PIN Guaranteed above)
        sess.previous_menu = "main_menu"
        sess.current_menu = "payments"
        sess.current_step = "summary"
        oq = db.query(Order)
        if farmer:
            oq = oq.filter(Order.farmer_id == farmer.id)
        elif buyer:
            oq = oq.filter(Order.buyer_id == buyer.id)
        order_ids = [o.id for o in oq.all()]
        pays = db.query(Payment).filter(Payment.order_id.in_(order_ids)).all() if order_ids else []
        if not pays:
            ta = "பணம் செலுத்தும் பதிவுகள் இல்லை. குறிப்பு: UZHAVAN360 உங்கள் UPI PIN/OTP-ஐ எப்போதும் கேட்காது. * - முதன்மை மெனு."
            en = "No payment tracking records found yet. Note: We never ask for UPI PIN or OTP. Press *."
            _log_turn(db, sess, digit, None, ta, en, "no_payments")
            db.commit()
            return serialize_ivr_session(db, sess)
        total_due = round(sum(float(p.total_amount or 0) for p in pays), 2)
        total_paid = round(sum(float(p.paid_amount or 0) for p in pays), 2)
        pending = round(sum(float(p.pending_amount or 0) for p in pays), 2)
        ta = (
            f"கட்டண கணக்கு சுருக்கம் ({len(pays)} ஆர்டர்கள்): "
            f"மொத்த தொகை ₹{total_due}, பெறப்பட்டது ₹{total_paid}, நிலுவை ₹{pending}. "
            "(குறிப்பு: இது FPO கணக்குப் பதிவு மட்டுமே; வங்கி கடவுச்சொல்/UPI PIN தேவையில்லை). * - முதன்மை மெனு."
        )
        en = (
            f"Payment Summary ({len(pays)} order(s)): Total Due Rs {total_due}, Paid Rs {total_paid}, Pending Rs {pending} "
            "(tracking-only FPO ledger). Press * for Main Menu."
        )
        _log_turn(db, sess, digit, None, ta, en, "viewed_payments_pin_verified")
        db.commit()
        return serialize_ivr_session(db, sess)

    if digit == "9":  # Expert Crop Support
        if not farmer:
            sess.current_menu = "main_menu"
            sess.current_step = "root"
            ta = "பயிர் நிபுணர் வழக்கு விவசாயிகளுக்கானது. FPO உதவிக்கு 8-ஐ அழுத்தவும்."
            en = "Expert crop case creation is for farmer accounts. Press 8 for FPO support."
            _log_turn(db, sess, digit, None, ta, en, "expert_non_farmer")
            db.commit()
            return serialize_ivr_session(db, sess)
        sess.previous_menu = "main_menu"
        sess.current_menu = "expert_support"
        sess.current_step = "select_issue"
        ta = (
            "பயிர் நிபுணர் உதவி — பிரச்சனையைத் தேர்ந்தெடுக்கவும்: "
            "1 - இலை மஞ்சள் / கருகல், "
            "2 - பூச்சி / புழு தாக்குதல், "
            "3 - வாடல் / நீர் பற்றாக்குறை, "
            "4 - மண் / உர ஆலோசனை. 0 - மீண்டும், * - பின் செல்ல."
        )
        en = (
            "Expert Crop Support — choose symptom: "
            "1 - Yellowing/Leaf Blight, 2 - Pest Attack, 3 - Wilting/Irrigation, 4 - Soil/Fertilizer. * - Back."
        )
        _log_turn(db, sess, digit, None, ta, en, "entered_expert_support")
        db.commit()
        return serialize_ivr_session(db, sess)

    ta, en = _main_menu_prompts("தவறான தேர்வு", "Invalid selection")
    _log_turn(db, sess, digit, None, ta, en, "invalid_main_key")
    db.commit()
    return serialize_ivr_session(db, sess)


def process_ivr_input(
    db: Session,
    session_code: str,
    digit: Optional[str] = None,
    speech_text: Optional[str] = None,
) -> Dict[str, Any]:
    """Process a single DTMF key press or speech fallback input on an active IVR session."""
    sess = db.query(IvrCallSession).filter(IvrCallSession.session_code == session_code).first()
    if not sess:
        raise KeyError("IVR session not found")
    if sess.session_status != "active":
        return serialize_ivr_session(db, sess)

    raw_key = (digit or "").strip()
    identity = lookup_caller(db, sess.caller_phone_normalized)
    state = _load_state(sess)

    # Natural Tamil/Tanglish speech input routed through Shared JARVIS Intelligence (when no DTMF key pressed)
    if not raw_key and speech_text and speech_text.strip():
        user_obj = identity.get("user")
        farmer_obj = identity.get("farmer")
        if user_obj:
            from app.services.jarvis.jarvis_service import JarvisIntelligenceService

            res = JarvisIntelligenceService(db).handle_turn(
                user=user_obj,
                message=speech_text.strip(),
                session_id=f"ivr-{session_code}",
                channel="button_phone_ivr",
                farmer_id=farmer_obj.id if farmer_obj else None,
            )
            ta = res.get("reply_ta") or "மீண்டும் சொல்லவும் அல்லது கீபேட் எண் அழுத்தவும்."
            en = res.get("reply_en") or "Please repeat or press a keypad digit."
            if res.get("status") == "clarification":
                ta = f"{ta} (முதன்மை மெனுவுக்கு * அழுத்தவும்)"
                en = f"{en} (Press * for Main Menu)"
            _log_turn(db, sess, "", speech_text.strip(), ta, en, f"jarvis_speech:{res.get('tool_used') or res.get('status')}")
            db.commit()
            return serialize_ivr_session(db, sess)

    # Global Key 0: Repeat current menu (except when entering multi-digit numbers like '50' or PIN '1234'!)
    if raw_key == "0" and sess.current_step not in {"enter_pin", "enter_bags"}:
        ta = sess.last_prompt_ta or _main_menu_prompts()[0]
        en = sess.last_prompt_en or _main_menu_prompts()[1]
        _log_turn(db, sess, raw_key, speech_text, ta, en, "repeat_prompt")
        db.commit()
        return serialize_ivr_session(db, sess)

    # Global Key *: Go Back to Main Menu / Previous Step
    if raw_key == "*":
        sess.previous_menu = sess.current_menu
        sess.current_menu = "main_menu"
        sess.current_step = "root"
        ta, en = _main_menu_prompts("முதன்மை மெனுவுக்கு திரும்பியது", "Returned to Main Menu")
        _log_turn(db, sess, raw_key, speech_text, ta, en, "back_to_main")
        db.commit()
        return serialize_ivr_session(db, sess)

    # PIN Verification Flow
    if sess.current_menu == "pin_auth" and sess.current_step == "enter_pin":
        pin_clean = re.sub(r"\D", "", raw_key.rstrip("#"))
        ok, status_msg = verify_user_ivr_pin(db, identity.get("user"), pin_clean)
        if not ok:
            if status_msg == "locked":
                ta = "தவறான PIN பலமுறை உள்ளிடப்பட்டதால் 15 நிமிடம் தற்காலிகமாக முடக்கப்பட்டது. FPO உதவிக்கு * பிறகு 8-ஐ அழுத்தவும்."
                en = "Too many wrong PIN attempts. Temporarily locked for 15 minutes. Press * then 8 for FPO help."
            else:
                ta = "தவறான PIN எண். மீண்டும் உங்கள் 4 இலக்க PIN எண்ணை உள்ளிடவும் (டெமோ: 1234). * - பின் செல்ல."
                en = "Incorrect PIN. Please enter your 4-digit IVR PIN (demo: 1234) or press * to go back."
            _log_turn(db, sess, "***", speech_text, ta, en, f"pin_failed:{status_msg}")
            db.commit()
            return serialize_ivr_session(db, sess)

        sess.pin_verified = True
        sess.is_authenticated = True
        after = state.pop("after_pin", {})
        _save_state(sess, state)
        pending_digit = after.get("pending_digit")
        db.flush()
        if pending_digit and pending_digit in "1234569":
            return _enter_menu(db, sess, identity, pending_digit)
        sess.current_menu = "main_menu"
        sess.current_step = "root"
        ta, en = _main_menu_prompts("PIN சரிபார்க்கப்பட்டது", "PIN verified")
        _log_turn(db, sess, "PIN_OK", speech_text, ta, en, "pin_verified")
        db.commit()
        return serialize_ivr_session(db, sess)

    # Main Menu Routing
    if sess.current_menu == "main_menu":
        if raw_key in {"1", "2", "3", "4", "5", "6", "7", "8", "9"}:
            return _enter_menu(db, sess, identity, raw_key)
        ta, en = _main_menu_prompts("1 முதல் 9 வரை ஒரு எண்ணை அழுத்தவும்", "Press a single digit from 1 to 9")
        _log_turn(db, sess, raw_key, speech_text, ta, en, "invalid_main_input")
        db.commit()
        return serialize_ivr_session(db, sess)

    # Menu 1: My Farm -> Add Crop subflow
    if sess.current_menu == "my_farm":
        if sess.current_step == "summary" and raw_key == "1":
            sess.current_step = "add_crop_select"
            ta, en = _crop_selection_prompts("புதிய பயிர் சேர்க்க", "Add New Crop")
            _log_turn(db, sess, raw_key, speech_text, ta, en, "farm_add_crop_prompt")
            db.commit()
            return serialize_ivr_session(db, sess)
        if sess.current_step == "summary" and raw_key == "3":
            return _enter_menu(db, sess, identity, "3")
        if sess.current_step == "add_crop_select" and raw_key in CROP_MENU_CATALOG:
            crop_info = CROP_MENU_CATALOG[raw_key]
            state["new_crop_key"] = raw_key
            _save_state(sess, state)
            sess.current_step = "add_crop_confirm"
            ta = (
                f"{crop_info['crop_name_ta']} (1 ஏக்கர், சாகுபடி நிலை) உங்கள் நிலத்தில் சேர்க்கப்பட உள்ளது. "
                "உறுதிப்படுத்த # அழுத்தவும், ரத்து செய்ய * அழுத்தவும்."
            )
            en = f"Ready to register {crop_info['crop_name']} (1 acre) on your farm. Press # to confirm or * to cancel."
            _log_turn(db, sess, raw_key, speech_text, ta, en, "farm_add_crop_confirm_prompt")
            db.commit()
            return serialize_ivr_session(db, sess)
        if sess.current_step == "add_crop_confirm" and raw_key == "#":
            crop_info = CROP_MENU_CATALOG[state["new_crop_key"]]
            farm = db.query(Farm).filter(Farm.farmer_id == sess.farmer_id).first()
            if not farm:
                farm = Farm(
                    farmer_id=sess.farmer_id,
                    farm_name="Main Farm",
                    village=identity["farmer"].village,
                    district=identity["farmer"].district,
                    total_area_acres=2.0,
                )
                db.add(farm)
                db.flush()
            cp = Crop(
                farm_id=farm.id,
                farmer_id=sess.farmer_id,
                crop_name=crop_info["crop_name"],
                crop_name_ta=crop_info["crop_name_ta"],
                variety=crop_info["variety"],
                area_acres=1.0,
                sowing_date=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                crop_stage="vegetative",
                expected_harvest_date=(datetime.now(timezone.utc) + timedelta(days=90)).strftime("%Y-%m-%d"),
                status="active",
                notes=f"Added via Voice IVR ({sess.session_code})",
                is_demo=False,
            )
            db.add(cp)
            db.flush()
            sess.current_step = "done"
            ta = f"{crop_info['crop_name_ta']} பயிர் என் நிலத்தில் சேர்க்கப்பட்டது. முதன்மை மெனுவுக்கு * அழுத்தவும்."
            en = f"{crop_info['crop_name']} registered in My Farm. Press * for Main Menu."
            _log_turn(db, sess, raw_key, speech_text, ta, en, "crop_registered_via_ivr", "crop", cp.id)
            db.commit()
            return serialize_ivr_session(db, sess)

    # Menu 2: Buy Produce -> Request / Pre-book top listing
    if sess.current_menu == "buy_produce" and raw_key == "1":
        listing_id = state.get("top_listing_id")
        if identity["buyer"] and listing_id:
            lst = db.query(HarvestListing).filter(HarvestListing.id == listing_id).first()
            if lst and lst.remaining_quantity_kg >= 100:
                bk_code = f"PRE-{datetime.now(timezone.utc).year}-{secrets.randbelow(9000) + 1000}"
                qty = min(500.0, lst.remaining_quantity_kg)
                lst.booked_quantity_kg = round(lst.booked_quantity_kg + qty, 2)
                lst.remaining_quantity_kg = round(lst.remaining_quantity_kg - qty, 2)
                bk = PreOrderBooking(
                    booking_code=bk_code,
                    harvest_listing_id=lst.id,
                    buyer_id=identity["buyer"].id,
                    farmer_id=lst.farmer_id,
                    requested_quantity_kg=qty,
                    reserved_quantity_kg=qty,
                    reference_market_price_per_kg=lst.reference_market_price_per_kg,
                    initial_offer_price_per_kg=lst.expected_price_per_kg,
                    current_offer_price_per_kg=lst.expected_price_per_kg,
                    booking_status="requested",
                    last_offered_by="buyer",
                    delivery_location=identity["buyer"].location,
                    expected_delivery_date=lst.expected_harvest_date,
                    idempotency_key=f"ivr-buy-{sess.session_code}-{lst.id}",
                    notes=f"Pre-booking requested via IVR ({sess.session_code}).",
                    is_demo=False,
                )
                db.add(bk)
                db.flush()
                ta = f"முன்பதிவு கோரிக்கை {bk_code} ({lst.crop_name}, {int(qty)} கிலோ) அனுப்பப்பட்டது. * - முதன்மை மெனு."
                en = f"Pre-order request {bk_code} ({lst.crop_name}, {int(qty)} kg) submitted. Press *."
                _log_turn(db, sess, raw_key, speech_text, ta, en, "preorder_created_via_ivr", "pre_order_booking", bk.id)
                db.commit()
                return serialize_ivr_session(db, sess)
        # Otherwise log FPO buying assistance callback
        cb_res = create_callback_request(
            db,
            caller_phone=sess.caller_phone_normalized,
            source_channel="ivr_menu",
            reason_category="buy_produce_inquiry",
            notes=f"Requested buying support on listing #{listing_id} via IVR {sess.session_code}.",
            preferred_language=sess.language,
            idempotency_key=f"ivr-buy-cb-{sess.session_code}",
        )
        ta = f"வாங்குதல் உதவி கோரிக்கை ({cb_res['callback']['request_code']}) பதிவானது. FPO அதிகாரி அழைப்பார். * - முதன்மை மெனு."
        en = f"Buy assistance callback ({cb_res['callback']['request_code']}) queued. Press * for Main Menu."
        _log_turn(db, sess, raw_key, speech_text, ta, en, "buy_callback_created")
        db.commit()
        return serialize_ivr_session(db, sess)

    # Menu 3: Sell Produce Multi-Step Flow
    if sess.current_menu == "sell_produce":
        if sess.current_step == "select_crop" and raw_key in CROP_MENU_CATALOG:
            crop_info = CROP_MENU_CATALOG[raw_key]
            state["sell_crop_key"] = raw_key
            _save_state(sess, state)
            sess.current_step = "enter_bags"
            ta = (
                f"{crop_info['crop_name_ta']} தேர்ந்தெடுக்கப்பட்டது. "
                f"எத்தனை {crop_info['unit_ta']} விற்பனை செய்ய உள்ளீர்கள்? "
                "எண்ணை உள்ளிடவும் (உதாரணம்: 50)."
            )
            en = (
                f"{crop_info['crop_name']} selected. Enter quantity in {crop_info['unit_en']} "
                "(e.g., enter 50)."
            )
            _log_turn(db, sess, raw_key, speech_text, ta, en, "sell_crop_selected")
            db.commit()
            return serialize_ivr_session(db, sess)

        if sess.current_step == "enter_bags":
            num_match = re.search(r"(\d+)", raw_key or (speech_text or ""))
            if not num_match or int(num_match.group(1)) <= 0:
                ta = "செல்லுபடியாகும் எண்ணை உள்ளிடவும் (உதாரணம்: 50)."
                en = "Please enter a valid positive number of bags/units (e.g., 50)."
                _log_turn(db, sess, raw_key, speech_text, ta, en, "sell_invalid_qty")
                db.commit()
                return serialize_ivr_session(db, sess)
            bags = int(num_match.group(1))
            state["sell_bags"] = bags
            _save_state(sess, state)
            sess.current_step = "select_harvest_time"
            crop_info = CROP_MENU_CATALOG[state["sell_crop_key"]]
            total_kg = int(bags * crop_info["kg_per_unit"])
            ta = (
                f"{bags} அலகு ({total_kg} கிலோ) {crop_info['crop_name_ta']}. "
                "அறுவடை எப்போது? 1 - இன்று தயார், 2 - 7 நாட்களில், 3 - 15 நாட்களில், 4 - 30 நாட்களில்."
            )
            en = (
                f"{bags} unit(s) ({total_kg} kg) of {crop_info['crop_name']}. "
                "Harvest window? 1-Ready now, 2-In 7 days, 3-In 15 days, 4-In 30 days."
            )
            _log_turn(db, sess, raw_key, speech_text, ta, en, "sell_bags_entered")
            db.commit()
            return serialize_ivr_session(db, sess)

        if sess.current_step == "select_harvest_time" and raw_key in HARVEST_WINDOW_MAP:
            win = HARVEST_WINDOW_MAP[raw_key]
            crop_info = CROP_MENU_CATALOG[state["sell_crop_key"]]
            bags = int(state["sell_bags"])
            total_kg = int(bags * crop_info["kg_per_unit"])
            state["sell_window_key"] = raw_key
            _save_state(sess, state)
            sess.current_step = "confirm"
            ta = (
                f"சரிபார்க்கவும்: {crop_info['crop_name_ta']}, {bags} மூட்டை ({total_kg} கிலோ), "
                f"{win['label_ta']}, எதிர்பார்க்கும் விலை கிலோ ₹{crop_info['agmarknet_ref']}. "
                "பதிவு செய்ய # அழுத்தவும், ரத்து செய்ய * அழுத்தவும்."
            )
            en = (
                f"Confirm listing: {crop_info['crop_name']}, {bags} units ({total_kg} kg), "
                f"{win['label_en']}, Ask Rs {crop_info['agmarknet_ref']}/kg. Press # to confirm or * to cancel."
            )
            _log_turn(db, sess, raw_key, speech_text, ta, en, "sell_confirmation_prompt")
            db.commit()
            return serialize_ivr_session(db, sess)

        if sess.current_step == "confirm" and raw_key == "#":
            ta, en, listing_id, _code = _execute_sell_listing(db, sess, state)
            sess.current_step = "completed"
            _log_turn(db, sess, raw_key, speech_text, ta, en, "sell_listing_created", "harvest_listing", listing_id)
            db.commit()
            return serialize_ivr_session(db, sess)

    # Menu 4: Confirm pending pre-order booking on #
    if sess.current_menu == "pre_bookings" and raw_key == "#":
        bk_id = state.get("pending_booking_id")
        if bk_id:
            bk = db.query(PreOrderBooking).filter(PreOrderBooking.id == bk_id).first()
            if bk and bk.booking_status in {"requested", "negotiating"}:
                bk.booking_status = "confirmed"
                bk.final_agreed_price_per_kg = bk.current_offer_price_per_kg
                bk.confirmed_at = datetime.now(timezone.utc)
                lst = db.query(HarvestListing).filter(HarvestListing.id == bk.harvest_listing_id).first()
                send_templated_sms(
                    db,
                    recipient_phone=sess.caller_phone_normalized,
                    template_key="preorder_confirmed",
                    language=sess.language,
                    variables={
                        "code": bk.booking_code,
                        "crop": lst.crop_name if lst else "Produce",
                        "qty": int(bk.requested_quantity_kg),
                        "price": bk.final_agreed_price_per_kg,
                    },
                    farmer_id=bk.farmer_id,
                    user_id=sess.user_id,
                    related_entity_type="pre_order_booking",
                    related_entity_id=bk.id,
                )
                ta = f"முன்பதிவு {bk.booking_code} உறுதிசெய்யப்பட்டது (₹{bk.final_agreed_price_per_kg}/கிலோ). * - முதன்மை மெனு."
                en = f"Pre-order {bk.booking_code} confirmed at Rs {bk.final_agreed_price_per_kg}/kg. Press *."
                _log_turn(db, sess, raw_key, speech_text, ta, en, "preorder_confirmed_via_ivr", "pre_order_booking", bk.id)
                db.commit()
                return serialize_ivr_session(db, sess)

    # Menu 7: Market Info crop lookup
    if sess.current_menu == "market_info" and raw_key in CROP_MENU_CATALOG:
        crop_info = CROP_MENU_CATALOG[raw_key]
        snap = _get_market_snapshot(db, crop_info)
        ask_txt_ta = (
            f"விவசாயிகள் கேட்கும் விலை ₹{snap['farmer_expected_min']}-₹{snap['farmer_expected_max']}"
            if snap["farmer_expected_min"]
            else "தற்போது விவசாயி பட்டியல் இல்லை"
        )
        offer_txt_ta = (
            f"வாங்குபவர் சலுகை ₹{snap['buyer_offer_min']}-₹{snap['buyer_offer_max']}"
            if snap["buyer_offer_min"]
            else "வாங்குபவர் சலுகை இல்லை"
        )
        agreed_txt_ta = (
            f", சமீபத்திய உறுதி விலை ₹{snap['recent_agreed_avg']}/கிலோ"
            if snap["recent_agreed_avg"]
            else ""
        )
        ta = (
            f"{crop_info['crop_name_ta']} சந்தை நிலவரம்: Agmarknet குறிப்பு விலை ₹{snap['agmarknet_reference_price_per_kg']}/கிலோ; "
            f"{ask_txt_ta}; {offer_txt_ta}{agreed_txt_ta}. "
            "(குறிப்பு: குறிப்பு விலையும் உறுதி விலையும் தனித்தனியாக காட்டப்படுகின்றன). 1-6 வேறு பயிர், * - முதன்மை மெனு."
        )
        en = (
            f"{crop_info['crop_name']} Market Info: Agmarknet Ref Rs {snap['agmarknet_reference_price_per_kg']}/kg | "
            f"Farmer Ask: {snap['farmer_expected_min'] or '-'} to {snap['farmer_expected_max'] or '-'} | "
            f"Buyer Offer: {snap['buyer_offer_min'] or '-'} to {snap['buyer_offer_max'] or '-'} | "
            f"Recent Agreed Avg: {snap['recent_agreed_avg'] or '-'}. Press 1-6 or *."
        )
        _log_turn(db, sess, raw_key, speech_text, ta, en, "market_price_read")
        db.commit()
        return serialize_ivr_session(db, sess, extra={"market_snapshot": snap})

    # Menu 8: FPO Support / Callback / Local Contacts
    if sess.current_menu == "fpo_support":
        if raw_key == "1":
            cb_res = create_callback_request(
                db,
                caller_phone=sess.caller_phone_normalized,
                source_channel="ivr_menu",
                reason_category="farmer_requested_callback",
                notes=f"Farmer/Caller pressed 8->1 during IVR call {sess.session_code}.",
                priority="high",
                preferred_language=sess.language,
                idempotency_key=f"ivr-cb-{sess.session_code}",
            )
            cb = cb_res["callback"]
            ta = (
                f"உங்கள் திரும்ப அழைப்பு கோரிக்கை பதிவானது (குறியீடு: {cb['request_code']}). "
                f"FPO அதிகாரி ({cb.get('assigned_officer_name') or 'FPO குழு'}) விரைவில் அழைப்பார். * - முதன்மை மெனு."
            )
            en = (
                f"Callback request {cb['request_code']} registered for {cb.get('assigned_officer_name') or 'FPO team'}. "
                "SMS confirmation sent. Press * for Main Menu."
            )
            _log_turn(db, sess, raw_key, speech_text, ta, en, "callback_requested_via_ivr", "callback_request", cb["id"])
            db.commit()
            return serialize_ivr_session(db, sess, extra={"callback": cb})

        if raw_key == "2":
            off = identity.get("assigned_fpo_officer") or (
                db.query(FpoOfficer)
                .filter(FpoOfficer.verification_status == "verified", FpoOfficer.is_active == True)  # noqa: E712
                .first()
            )
            if not off:
                ta = "சரிபார்க்கப்பட்ட FPO அதிகாரி விவரம் இல்லை. 1-ஐ அழுத்தி திரும்ப அழைப்பு கோரவும்."
                en = "No verified FPO officer assigned. Press 1 to queue a general callback."
            else:
                avail_ta = f" ({off.availability_status})" if off.availability_status else ""
                ta = f"உங்கள் FPO அதிகாரி: {off.officer_name}, {off.fpo_name}{avail_ta}. தொலைபேசி எண்: {off.phone}. * - முதன்மை மெனு."
                en = f"Assigned FPO Officer: {off.officer_name} ({off.fpo_name}), Phone: {off.phone}. Press *."
            _log_turn(db, sess, raw_key, speech_text, ta, en, "heard_fpo_officer_contact")
            db.commit()
            return serialize_ivr_session(db, sess)

        if raw_key == "3":
            q = db.query(LocalSupportContact).filter(
                LocalSupportContact.verification_status == "verified",
                LocalSupportContact.is_active == True,  # noqa: E712
            )
            if identity.get("district"):
                district_contacts = q.filter(LocalSupportContact.district == identity["district"]).limit(3).all()
                contacts = district_contacts or q.limit(3).all()
            else:
                contacts = q.limit(3).all()
            if not contacts:
                ta = "உங்கள் பகுதியில் சரிபார்க்கப்பட்ட உள்ளூர் உதவி எண்கள் இன்னும் சேர்க்கப்படவில்லை. * - முதன்மை மெனு."
                en = "No verified local support contacts listed yet for your district. Press *."
            else:
                items_ta = "; ".join([f"{c.service_label_ta}: {c.name} ({c.phone}, {c.village})" for c in contacts])
                items_en = "; ".join([f"{c.service_label_en}: {c.name} ({c.phone}, {c.village})" for c in contacts])
                ta = f"சரிபார்க்கப்பட்ட உள்ளூர் உதவி எண்கள்: {items_ta}. * - முதன்மை மெனு."
                en = f"Verified Local Support Contacts: {items_en}. Press *."
            _log_turn(db, sess, raw_key, speech_text, ta, en, "heard_verified_local_contacts")
            db.commit()
            return serialize_ivr_session(db, sess)

    # Menu 9: Expert Support Case Creation
    if sess.current_menu == "expert_support":
        if sess.current_step == "select_issue" and raw_key in EXPERT_ISSUE_MAP:
            title_en, title_ta = EXPERT_ISSUE_MAP[raw_key]
            state["expert_issue_key"] = raw_key
            _save_state(sess, state)
            sess.current_step = "confirm"
            ta = f"பயிர் பிரச்சனை: {title_ta}. நிபுணர் வழக்கு பதிவு செய்ய # அழுத்தவும், ரத்து செய்ய * அழுத்தவும்."
            en = f"Issue: {title_en}. Press # to log a Support Case for FPO/Expert review, or * to cancel."
            _log_turn(db, sess, raw_key, speech_text, ta, en, "expert_issue_selected")
            db.commit()
            return serialize_ivr_session(db, sess)

        if sess.current_step == "confirm" and raw_key == "#":
            issue_key = state.get("expert_issue_key", "1")
            title_en, title_ta = EXPERT_ISSUE_MAP[issue_key]
            farmer = identity["farmer"]
            first_crop = db.query(Crop).filter(Crop.farmer_id == farmer.id).first()
            case_code = f"CASE-{datetime.now(timezone.utc).year}-{secrets.randbelow(9000) + 1000}"
            case = SupportCase(
                case_code=case_code,
                farmer_id=farmer.id,
                crop_id=first_crop.id if first_crop else None,
                crop_name=first_crop.crop_name if first_crop else "Paddy",
                problem_title=f"IVR: {title_en}",
                original_message=f"Farmer reported '{title_en}' ({title_ta}) via Button Phone Voice IVR ({sess.session_code}).",
                transcript=f"Voice IVR selection {issue_key}: {title_ta}",
                normalized_summary=f"Keypad IVR crop support request: {title_en}",
                requires_expert=True,
                priority="high",
                status="New",
                is_demo=False,
            )
            db.add(case)
            db.flush()
            db.add(
                CaseUpdate(
                    support_case_id=case.id,
                    author_user_id=sess.user_id,
                    author_role="farmer",
                    author_name=farmer.full_name,
                    update_type="guidance",
                    message=f"Created automatically from IVR session {sess.session_code}.",
                    is_internal=False,
                    new_status="New",
                )
            )
            send_templated_sms(
                db,
                recipient_phone=sess.caller_phone_normalized,
                template_key="support_case_created",
                language=sess.language,
                variables={"code": case_code},
                farmer_id=farmer.id,
                user_id=sess.user_id,
                related_entity_type="support_case",
                related_entity_id=case.id,
            )
            sess.current_step = "done"
            ta = f"உங்கள் பயிர் உதவி வழக்கு {case_code} பதிவானது. நிபுணர் விரைவில் வழிகாட்டுவார். * - முதன்மை மெனு."
            en = f"Support Case {case_code} created and queued for expert review. SMS sent. Press *."
            _log_turn(db, sess, raw_key, speech_text, ta, en, "support_case_created_via_ivr", "support_case", case.id)
            db.commit()
            return serialize_ivr_session(db, sess, extra={"support_case_code": case_code})

    ta = "தவறான உள்ளீடு. 0 - மீண்டும் கேட்க, * - முதன்மை மெனுவுக்குச் செல்ல."
    en = "Invalid input for this step. Press 0 to repeat or * for Main Menu."
    _log_turn(db, sess, raw_key, speech_text, ta, en, "invalid_step_input")
    db.commit()
    return serialize_ivr_session(db, sess)
