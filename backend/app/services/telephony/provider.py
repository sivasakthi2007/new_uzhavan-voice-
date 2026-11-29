"""Provider-independent telephony signature verification, missed-call capture, and callback lifecycle."""
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import (
    CallAttempt,
    CallbackRequest,
    CaseUpdate,
    SupportCase,
    TelephonyWebhookEvent,
    User,
)
from app.services.ivr.identity_service import lookup_caller, mask_phone, normalize_phone
from app.services.notifications.sms_service import send_templated_sms


def get_telephony_status() -> Dict[str, Any]:
    settings = get_settings()
    live_tel = settings.is_live_telephony_configured
    live_sms = settings.is_live_sms_configured
    return {
        "telephony_provider": settings.TELEPHONY_PROVIDER,
        "telephony_mode": "LIVE_PROVIDER" if live_tel else "SIMULATOR_MODE",
        "is_live_telephony_configured": live_tel,
        "helpline_number": settings.TELEPHONY_HELPLINE_NUMBER,
        "missed_call_number": settings.TELEPHONY_MISSED_CALL_NUMBER,
        "sms_provider": settings.SMS_PROVIDER,
        "sms_mode": "LIVE_PROVIDER" if live_sms else "SIMULATOR_MODE",
        "is_live_sms_configured": live_sms,
        "sms_sender_id": settings.SMS_SENDER_ID,
        "note": (
            f"Live telephony ({settings.TELEPHONY_PROVIDER}) and SMS ({settings.SMS_PROVIDER}) configured."
            if live_tel and live_sms
            else "Running in local SIMULATOR_MODE. Configure TELEPHONY_PROVIDER / SMS_PROVIDER credentials for real PSTN & carrier SMS."
        ),
    }


def verify_webhook_signature(raw_body: bytes, signature_header: Optional[str]) -> bool:
    settings = get_settings()
    secret = settings.TELEPHONY_WEBHOOK_SECRET.strip()
    if not secret:
        # In simulator_local without webhook secret, allow local simulator calls
        return not settings.is_live_telephony_configured
    if not signature_header:
        return False
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    provided = signature_header.replace("sha256=", "").strip()
    return hmac.compare_digest(expected, provided)


def record_webhook_event(
    db: Session,
    provider_name: str,
    event_type: str,
    provider_event_id: Optional[str],
    caller_phone: Optional[str],
    payload: Dict[str, Any],
    signature_valid: bool,
) -> Optional[TelephonyWebhookEvent]:
    """Persist webhook receipt and detect duplicate provider_event_id."""
    if provider_event_id:
        existing = (
            db.query(TelephonyWebhookEvent)
            .filter(TelephonyWebhookEvent.provider_event_id == provider_event_id)
            .first()
        )
        if existing:
            return None  # Caller treats None as duplicate_ignored

    ev = TelephonyWebhookEvent(
        provider_name=provider_name,
        event_type=event_type,
        provider_event_id=provider_event_id,
        caller_phone_normalized=normalize_phone(caller_phone) if caller_phone else None,
        signature_valid=signature_valid,
        processing_status="processed" if signature_valid else "rejected",
        payload_json=json.dumps(payload, ensure_ascii=False),
    )
    db.add(ev)
    db.flush()
    return ev


def create_callback_request(
    db: Session,
    caller_phone: str,
    source_channel: str,
    reason_category: str = "general_support",
    notes: Optional[str] = None,
    priority: str = "medium",
    preferred_language: str = "ta",
    idempotency_key: Optional[str] = None,
    send_ack_sms: bool = True,
) -> Dict[str, Any]:
    """
    Create or deduplicate a callback request linked to Farmer/Buyer/FpoOfficer.
    Also links/opens a SupportCase when appropriate so FPO sees unified tracking.
    """
    norm_phone = normalize_phone(caller_phone)
    if not norm_phone:
        raise ValueError("Valid caller phone number is required")

    if idempotency_key:
        existing_idem = (
            db.query(CallbackRequest).filter(CallbackRequest.idempotency_key == idempotency_key).first()
        )
        if existing_idem:
            return {"duplicate": True, "callback": serialize_callback(db, existing_idem)}

    # Prevent rapid duplicate active missed-call entries from same phone within 10 minutes
    recent_cutoff = datetime.now(timezone.utc) - timedelta(minutes=10)
    recent_open = (
        db.query(CallbackRequest)
        .filter(
            CallbackRequest.caller_phone_normalized == norm_phone,
            CallbackRequest.source_channel == source_channel,
            CallbackRequest.callback_status.in_(["pending", "assigned", "calling", "retry_scheduled"]),
        )
        .order_by(CallbackRequest.id.desc())
        .first()
    )
    if recent_open and recent_open.created_at:
        created = recent_open.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        if created >= recent_cutoff:
            return {"duplicate": True, "callback": serialize_callback(db, recent_open)}

    identity = lookup_caller(db, norm_phone)
    farmer = identity["farmer"]
    buyer = identity["buyer"]
    assigned_officer = identity["assigned_fpo_officer"]

    support_case_id = None
    if farmer:
        case = SupportCase(
            case_code=f"CASE-{datetime.now(timezone.utc).year}-{secrets.randbelow(9000) + 1000}",
            farmer_id=farmer.id,
            crop_name="General Support",
            problem_title=f"Callback Request ({source_channel.replace('_', ' ').title()})",
            original_message=notes or f"Requested callback via {source_channel} ({norm_phone}).",
            transcript=notes or f"Channel: {source_channel}, Phone: {mask_phone(norm_phone)}",
            normalized_summary=f"{source_channel} callback queued for {farmer.full_name}.",
            priority=priority,
            status="New",
            is_demo=False,
        )
        db.add(case)
        db.flush()
        db.add(
            CaseUpdate(
                support_case_id=case.id,
                author_user_id=identity["user"].id if identity["user"] else None,
                author_role=identity["caller_role"] if identity["caller_role"] != "unknown" else "farmer",
                author_name=identity["display_name"],
                update_type="guidance",
                message=f"Support case linked automatically from {source_channel} callback request.",
                is_internal=False,
                new_status="New",
            )
        )
        support_case_id = case.id

    code = f"CB-{datetime.now(timezone.utc).year}-{secrets.randbelow(9000) + 1000}"
    cb = CallbackRequest(
        request_code=code,
        source_channel=source_channel,
        caller_phone_raw=caller_phone,
        caller_phone_normalized=norm_phone,
        farmer_id=farmer.id if farmer else None,
        buyer_id=buyer.id if buyer else None,
        support_case_id=support_case_id,
        assigned_officer_id=assigned_officer.id if assigned_officer else None,
        district=identity["district"],
        preferred_language=preferred_language or identity["preferred_language"] or "ta",
        reason_category=reason_category,
        notes=notes or f"Callback requested via {source_channel}",
        priority=priority,
        callback_status="assigned" if assigned_officer else "pending",
        attempt_count=0,
        max_attempts=3,
        idempotency_key=idempotency_key,
        is_demo=False,
    )
    db.add(cb)
    db.flush()

    sms_result = None
    if send_ack_sms:
        tpl = "missed_call_ack" if source_channel == "missed_call" else "callback_ack"
        sms_result = send_templated_sms(
            db,
            recipient_phone=norm_phone,
            template_key=tpl,
            language=cb.preferred_language,
            variables={"code": code, "officer": assigned_officer.officer_name if assigned_officer else "FPO"},
            farmer_id=cb.farmer_id,
            user_id=identity["user"].id if identity["user"] else None,
            related_entity_type="callback_request",
            related_entity_id=cb.id,
        )

    db.commit()
    db.refresh(cb)
    return {
        "duplicate": False,
        "callback": serialize_callback(db, cb),
        "sms": sms_result,
    }


def serialize_callback(db: Session, cb: CallbackRequest, mask_phones: bool = True) -> Dict[str, Any]:
    identity = lookup_caller(db, cb.caller_phone_normalized)
    attempts = (
        db.query(CallAttempt)
        .filter(CallAttempt.callback_request_id == cb.id)
        .order_by(CallAttempt.attempt_number.asc())
        .all()
    )
    assigned_officer = cb.assigned_officer_id
    officer_name = None
    if assigned_officer:
        from app.models.entities import FpoOfficer

        off = db.query(FpoOfficer).filter(FpoOfficer.id == assigned_officer).first()
        officer_name = off.officer_name if off else None

    return {
        "id": cb.id,
        "request_code": cb.request_code,
        "source_channel": cb.source_channel,
        "caller_phone_masked": mask_phone(cb.caller_phone_normalized),
        "caller_phone": cb.caller_phone_normalized if not mask_phones else mask_phone(cb.caller_phone_normalized),
        "caller_name": identity["display_name"],
        "caller_role": identity["caller_role"],
        "farmer_id": cb.farmer_id,
        "buyer_id": cb.buyer_id,
        "support_case_id": cb.support_case_id,
        "assigned_officer_id": cb.assigned_officer_id,
        "assigned_officer_name": officer_name,
        "assigned_user_id": cb.assigned_user_id,
        "district": cb.district,
        "preferred_language": cb.preferred_language,
        "reason_category": cb.reason_category,
        "notes": cb.notes,
        "priority": cb.priority,
        "callback_status": cb.callback_status,
        "attempt_count": cb.attempt_count,
        "max_attempts": cb.max_attempts,
        "next_retry_at": cb.next_retry_at.isoformat() if cb.next_retry_at else None,
        "is_demo": cb.is_demo,
        "created_at": cb.created_at.isoformat() if cb.created_at else None,
        "resolved_at": cb.resolved_at.isoformat() if cb.resolved_at else None,
        "attempts": [
            {
                "id": a.id,
                "attempt_number": a.attempt_number,
                "staff_name": a.staff_name,
                "call_outcome": a.call_outcome,
                "duration_seconds": a.duration_seconds,
                "summary": a.summary,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in attempts
        ],
    }


def record_callback_attempt(
    db: Session,
    cb: CallbackRequest,
    staff: User,
    call_outcome: str,
    duration_seconds: Optional[int],
    summary: Optional[str],
    escalate_to_case: bool = False,
) -> Dict[str, Any]:
    cb.attempt_count = (cb.attempt_count or 0) + 1
    attempt = CallAttempt(
        callback_request_id=cb.id,
        attempt_number=cb.attempt_count,
        staff_user_id=staff.id,
        staff_name=staff.full_name,
        call_outcome=call_outcome,
        duration_seconds=duration_seconds,
        summary=summary,
    )
    db.add(attempt)

    if call_outcome in {"resolved", "connected"} and not escalate_to_case:
        cb.callback_status = "completed"
        cb.resolved_at = datetime.now(timezone.utc)
        cb.next_retry_at = None
    elif escalate_to_case:
        cb.callback_status = "escalated"
        cb.priority = "high"
    elif call_outcome in {"no_answer", "busy", "switched_off"}:
        if cb.attempt_count >= cb.max_attempts:
            cb.callback_status = "escalated"
            cb.priority = "high"
        else:
            cb.callback_status = "retry_scheduled"
            cb.next_retry_at = datetime.now(timezone.utc) + timedelta(minutes=30)
    elif call_outcome == "wrong_number":
        cb.callback_status = "cancelled"
    else:
        cb.callback_status = "calling"

    if cb.support_case_id:
        db.add(
            CaseUpdate(
                support_case_id=cb.support_case_id,
                author_user_id=staff.id,
                author_role=staff.role,
                author_name=staff.full_name,
                update_type="guidance",
                message=f"Callback attempt #{cb.attempt_count} ({call_outcome}): {summary or 'Logged by FPO officer.'}",
                is_internal=False,
                new_status="Resolved" if cb.callback_status == "completed" else "Under Review",
            )
        )
        case = db.query(SupportCase).filter(SupportCase.id == cb.support_case_id).first()
        if case:
            case.status = "Resolved" if cb.callback_status == "completed" else "Under Review"

    db.commit()
    db.refresh(cb)
    return serialize_callback(db, cb)
