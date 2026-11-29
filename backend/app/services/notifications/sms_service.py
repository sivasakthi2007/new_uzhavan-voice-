"""Provider-independent SMS notification service with Tamil templates and honest delivery status."""
import secrets
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import Farmer, SmsMessageLog, User
from app.services.ivr.identity_service import mask_phone, normalize_phone

SMS_TEMPLATES = {
    "missed_call_ack": {
        "ta": "UZHAVAN360: உங்கள் மிஸ்டு கால் பதிவானது ({code}). FPO அதிகாரி ({officer}) விரைவில் அழைப்பார்.",
        "en": "UZHAVAN360: Your missed call is logged ({code}). FPO officer ({officer}) will call back shortly.",
    },
    "callback_ack": {
        "ta": "UZHAVAN360: திரும்ப அழைப்பு கோரிக்கை பதிவானது ({code}). எண்: {code}. விரைவில் தொடர்பு கொள்ளப்படும்.",
        "en": "UZHAVAN360: Callback request registered ({code}). Our team will call you back shortly.",
    },
    "harvest_listing_created": {
        "ta": "UZHAVAN360: {crop} {qty} கிலோ விற்பனை பதிவு செய்யப்பட்டது ({code}). விலை: கிலோ ₹{price}.",
        "en": "UZHAVAN360: Harvest listing {code} published for {crop} ({qty} kg) at Rs {price}/kg.",
    },
    "preorder_confirmed": {
        "ta": "UZHAVAN360: முன்பதிவு {code} உறுதிசெய்யப்பட்டது ({crop}, {qty} கிலோ, ₹{price}/கிலோ).",
        "en": "UZHAVAN360: Pre-order {code} confirmed ({crop}, {qty} kg at Rs {price}/kg).",
    },
    "order_status_update": {
        "ta": "UZHAVAN360: ஆர்டர் {code} நிலை: {status}. விவரங்களுக்கு IVR 5-ஐ அழுத்தவும்.",
        "en": "UZHAVAN360: Order {code} status updated to {status}. Press 5 on IVR for details.",
    },
    "payment_status_update": {
        "ta": "UZHAVAN360: ஆர்டர் {code} பணம் செலுத்தல் பதிவு: ₹{paid} பெறப்பட்டது, நிலுவை ₹{pending}.",
        "en": "UZHAVAN360: Payment tracking for order {code}: Rs {paid} received, Rs {pending} pending.",
    },
    "support_case_created": {
        "ta": "UZHAVAN360: பயிர் உதவி வழக்கு {code} பதிவானது. FPO நிபுணர் விரைவில் வழிகாட்டுவார்.",
        "en": "UZHAVAN360: Support case {code} logged. FPO/expert team will review and respond.",
    },
    "market_price_digest": {
        "ta": "UZHAVAN360 சந்தை குறிப்பு ({crop}): Agmarknet ₹{ref}/கிலோ (குறிப்பு விலை மட்டுமே).",
        "en": "UZHAVAN360 Market Ref ({crop}): Agmarknet Rs {ref}/kg (reference only).",
    },
}


class SafeFormatDict(dict):
    def __missing__(self, key):
        return "-"


def render_sms_template(template_key: str, language: str, variables: Dict[str, Any]) -> str:
    tpl_group = SMS_TEMPLATES.get(template_key)
    lang = "ta" if language not in {"ta", "en"} else language
    if not tpl_group:
        custom = variables.get("message") or variables.get("text") or f"UZHAVAN360 notification ({template_key})."
        return str(custom)
    tpl = tpl_group.get(lang) or tpl_group.get("ta") or ""
    return tpl.format_map(SafeFormatDict(variables or {}))


def send_templated_sms(
    db: Session,
    recipient_phone: str,
    template_key: str,
    language: str = "ta",
    message_body: Optional[str] = None,
    variables: Optional[Dict[str, Any]] = None,
    farmer_id: Optional[int] = None,
    user_id: Optional[int] = None,
    related_entity_type: Optional[str] = None,
    related_entity_id: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Create SMS message record respecting opt-out consent and provider state.
    Never claims live SMS delivery when SMS provider credentials are not configured.
    """
    settings = get_settings()
    norm_phone = normalize_phone(recipient_phone)
    body = message_body or render_sms_template(template_key, language, variables or {})

    # Check SMS opt-in consent when user_id or farmer_id links to a user
    user_obj = None
    if user_id:
        user_obj = db.query(User).filter(User.id == user_id).first()
    elif farmer_id:
        farmer_obj = db.query(Farmer).filter(Farmer.id == farmer_id).first()
        if farmer_obj and farmer_obj.user_id:
            user_obj = db.query(User).filter(User.id == farmer_obj.user_id).first()

    has_consent = True if user_obj is None else bool(user_obj.sms_consent)

    if not has_consent:
        delivery_status = "skipped_no_consent"
        provider_msg_id = None
        err = "User opted out of SMS notifications."
    elif settings.is_live_sms_configured:
        # Provider adapter boundary: queued for configured SMS gateway
        delivery_status = "queued_with_provider"
        provider_msg_id = f"{settings.SMS_PROVIDER.upper()}-{secrets.token_hex(4).upper()}"
        err = None
    elif settings.SMS_PROVIDER.lower() in {"none", "unconfigured"}:
        delivery_status = "provider_not_configured"
        provider_msg_id = None
        err = "SMS_PROVIDER is unconfigured; message logged only."
    else:
        delivery_status = "simulated_queued"
        provider_msg_id = f"SIM-SMS-{secrets.token_hex(4).upper()}"
        err = None

    code = f"SMS-{datetime.now(timezone.utc).year}-{secrets.randbelow(9000) + 1000}"
    log = SmsMessageLog(
        message_code=code,
        recipient_phone_raw=recipient_phone,
        recipient_phone_normalized=norm_phone or recipient_phone,
        farmer_id=farmer_id,
        user_id=user_obj.id if user_obj else user_id,
        template_key=template_key,
        language=language,
        message_body=body,
        provider_name=settings.SMS_PROVIDER,
        provider_message_id=provider_msg_id,
        delivery_status=delivery_status,
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id,
        error_message=err,
        is_demo=False,
    )
    db.add(log)
    db.flush()

    return serialize_sms_log(log)


def serialize_sms_log(log: SmsMessageLog) -> Dict[str, Any]:
    return {
        "id": log.id,
        "message_code": log.message_code,
        "recipient_phone_masked": mask_phone(log.recipient_phone_normalized),
        "farmer_id": log.farmer_id,
        "template_key": log.template_key,
        "language": log.language,
        "message_body": log.message_body,
        "provider_name": log.provider_name,
        "provider_message_id": log.provider_message_id,
        "delivery_status": log.delivery_status,
        "related_entity_type": log.related_entity_type,
        "related_entity_id": log.related_entity_id,
        "error_message": log.error_message,
        "is_demo": log.is_demo,
        "created_at": log.created_at.isoformat() if log.created_at else None,
    }


def update_sms_delivery_status(
    db: Session,
    provider_message_id: str,
    delivery_status: str,
    error_message: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    log = (
        db.query(SmsMessageLog)
        .filter(SmsMessageLog.provider_message_id == provider_message_id)
        .first()
    )
    if not log:
        return None
    log.delivery_status = delivery_status
    if error_message:
        log.error_message = error_message
    db.commit()
    db.refresh(log)
    return serialize_sms_log(log)
