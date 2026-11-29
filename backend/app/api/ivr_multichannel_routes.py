"""Unified Voice IVR, Missed-Call, Callback Queue, and SMS Multi-Channel Endpoints."""
import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    get_current_user,
    get_farmer_for_user,
    get_optional_user,
    require_roles,
)
from app.database.session import get_db
from app.models.entities import (
    Buyer,
    CallbackRequest,
    Farmer,
    FpoOfficer,
    IvrCallSession,
    LocalSupportContact,
    SmsMessageLog,
    SupportCase,
    TelephonyWebhookEvent,
    User,
)
from app.schemas.domain import (
    CallAttemptCreateRequest,
    CallbackAssignRequest,
    CallbackRequestCreate,
    CallbackStatusUpdateRequest,
    CallerLookupRequest,
    IvrEndCallRequest,
    IvrInputRequest,
    IvrStartCallRequest,
    MissedCallWebhookRequest,
    SetIvrPinRequest,
    SmsDeliveryWebhookRequest,
    SmsSendRequest,
    TelephonyConfigOut,
    VerifyIvrPinRequest,
)
from app.services.ivr.identity_service import (
    lookup_caller,
    mask_phone,
    normalize_phone,
    set_user_ivr_pin,
    verify_user_ivr_pin,
)
from app.services.ivr.ivr_engine import (
    end_ivr_call,
    process_ivr_input,
    serialize_ivr_session,
    start_ivr_call,
)
from app.services.notifications.sms_service import (
    send_templated_sms,
    serialize_sms_log,
    update_sms_delivery_status,
)
from app.services.telephony.provider import (
    create_callback_request,
    get_telephony_status,
    record_callback_attempt,
    record_webhook_event,
    serialize_callback,
    verify_webhook_signature,
)


router = APIRouter(prefix="/api", tags=["ivr-multichannel"])


def _ensure_simulator_or_auth(current_user: Optional[User]) -> None:
    settings = get_settings()
    if current_user is None and not settings.DEMO_AUTH_ENABLED:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required for IVR simulator when DEMO_AUTH_ENABLED is false.",
        )


@router.get("/telephony/config", response_model=TelephonyConfigOut)
def get_channel_config():
    """Return configured official UZHAVAN360 helpline numbers and honest provider mode."""
    return get_telephony_status()


@router.get("/ivr/callers/demo-list")
def list_demo_callers(
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """Provide demo caller presets for the Button Phone Web Simulator when DEMO_AUTH_ENABLED is true."""
    settings = get_settings()
    if not settings.DEMO_AUTH_ENABLED and (current_user is None or current_user.role not in {"fpo_staff", "admin"}):
        raise HTTPException(status_code=403, detail="Demo caller presets disabled in production.")

    farmers = db.query(Farmer).filter(Farmer.is_demo == True).order_by(Farmer.id.asc()).all()  # noqa: E712
    buyers = db.query(Buyer).filter(Buyer.is_demo == True).order_by(Buyer.id.asc()).all()  # noqa: E712
    officers = db.query(FpoOfficer).filter(FpoOfficer.is_demo == True).order_by(FpoOfficer.id.asc()).all()  # noqa: E712

    presets = []
    for f in farmers[:2]:
        presets.append(
            {
                "label": f"Farmer: {f.full_name} ({f.district})",
                "label_ta": f"விவசாயி: {f.tamil_name or f.full_name}",
                "role": "farmer",
                "phone": f.phone,
                "demo_pin": "1234",
            }
        )
    for b in buyers[:1]:
        presets.append(
            {
                "label": f"Buyer: {b.organization_name}",
                "label_ta": f"வாங்குபவர்: {b.organization_name}",
                "role": "buyer",
                "phone": b.phone,
                "demo_pin": "1234",
            }
        )
    for o in officers[:1]:
        presets.append(
            {
                "label": f"FPO Officer: {o.officer_name}",
                "label_ta": f"FPO அதிகாரி: {o.officer_name}",
                "role": "fpo_staff",
                "phone": o.phone,
                "demo_pin": "1234",
            }
        )
    presets.append(
        {
            "label": "Unregistered Button Phone Caller",
            "label_ta": "பதிவு செய்யாத புதிய அழைப்பாளர்",
            "role": "unknown",
            "phone": "9000012345",
            "demo_pin": None,
        }
    )
    return {"presets": presets}


@router.post("/ivr/lookup-caller")
def api_lookup_caller(
    payload: CallerLookupRequest,
    current_user: User = Depends(require_roles("fpo_staff", "expert", "admin")),
    db: Session = Depends(get_db),
):
    info = lookup_caller(db, payload.phone)
    return {
        "recognized": info["recognized"],
        "phone_normalized": info["phone_normalized"],
        "masked_phone": info["masked_phone"],
        "caller_role": info["caller_role"],
        "display_name": info["display_name"],
        "tamil_name": info["tamil_name"],
        "district": info["district"],
        "farmer_id": info["farmer"].id if info["farmer"] else None,
        "buyer_id": info["buyer"].id if info["buyer"] else None,
        "assigned_fpo_officer_name": info["assigned_fpo_officer"].officer_name if info["assigned_fpo_officer"] else None,
        "has_ivr_pin": info["has_ivr_pin"],
    }


@router.post("/ivr/pin/set")
def api_set_ivr_pin(
    payload: SetIvrPinRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    set_user_ivr_pin(db, current_user, payload.pin)
    db.commit()
    return {"message": "IVR PIN updated successfully.", "has_ivr_pin": True}


@router.post("/ivr/pin/verify")
def api_verify_ivr_pin(
    payload: VerifyIvrPinRequest,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    _ensure_simulator_or_auth(current_user)
    sess = None
    phone_to_check = payload.phone
    if payload.session_code:
        sess = db.query(IvrCallSession).filter(IvrCallSession.session_code == payload.session_code).first()
        if not sess:
            raise HTTPException(status_code=404, detail="IVR session not found")
        phone_to_check = sess.caller_phone_normalized

    if not phone_to_check:
        raise HTTPException(status_code=400, detail="Either session_code or phone is required")

    identity = lookup_caller(db, phone_to_check)
    ok, reason = verify_user_ivr_pin(db, identity.get("user"), payload.pin)
    if not ok:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"IVR PIN verification failed: {reason}")
    if sess:
        sess.pin_verified = True
        sess.is_authenticated = True
        db.commit()
    return {"verified": True, "caller_role": identity["caller_role"], "display_name": identity["display_name"]}


@router.post("/ivr/call/start", status_code=status.HTTP_201_CREATED)
async def api_start_ivr_call(
    request: Request,
    payload: IvrStartCallRequest,
    x_uzhavan_signature: Optional[str] = Header(default=None),
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    if payload.channel_mode == "pstn_webhook":
        raw_body = await request.body()
        if not verify_webhook_signature(raw_body, x_uzhavan_signature):
            record_webhook_event(
                db,
                provider_name=get_settings().TELEPHONY_PROVIDER,
                event_type="ivr_call_start",
                provider_event_id=payload.external_call_sid,
                caller_phone=payload.caller_phone,
                payload=payload.model_dump(),
                signature_valid=False,
            )
            db.commit()
            raise HTTPException(status_code=401, detail="Invalid webhook signature")
    else:
        _ensure_simulator_or_auth(current_user)

    try:
        return start_ivr_call(
            db,
            caller_phone=payload.caller_phone,
            called_number=payload.called_number,
            channel_mode=payload.channel_mode,
            language=payload.language,
            external_call_sid=payload.external_call_sid,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/ivr/call/input")
async def api_ivr_input(
    request: Request,
    payload: IvrInputRequest,
    x_uzhavan_signature: Optional[str] = Header(default=None),
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    sess = db.query(IvrCallSession).filter(IvrCallSession.session_code == payload.session_code).first()
    if not sess:
        raise HTTPException(status_code=404, detail="IVR session not found")
    if sess.channel_mode == "pstn_webhook":
        raw_body = await request.body()
        if not verify_webhook_signature(raw_body, x_uzhavan_signature):
            raise HTTPException(status_code=401, detail="Invalid webhook signature")
    else:
        _ensure_simulator_or_auth(current_user)

    try:
        return process_ivr_input(
            db,
            session_code=payload.session_code,
            digit=payload.digit,
            speech_text=payload.speech_text,
        )
    except KeyError:
        raise HTTPException(status_code=404, detail="IVR session not found")


@router.post("/ivr/call/end")
def api_end_ivr_call(
    payload: IvrEndCallRequest,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    _ensure_simulator_or_auth(current_user)
    try:
        return end_ivr_call(db, session_code=payload.session_code, reason=payload.reason)
    except KeyError:
        raise HTTPException(status_code=404, detail="IVR session not found")


@router.get("/ivr/sessions")
def list_ivr_sessions(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(IvrCallSession)
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own:
            return []
        q = q.filter(IvrCallSession.farmer_id == own.id)
    elif current_user.role == "buyer":
        own_b = db.query(Buyer).filter(Buyer.user_id == current_user.id).first()
        if not own_b:
            return []
        q = q.filter(IvrCallSession.buyer_id == own_b.id)
    elif current_user.role not in {"fpo_staff", "expert", "admin"}:
        raise HTTPException(status_code=403, detail="Not authorized to list IVR call sessions")

    if status_filter:
        q = q.filter(IvrCallSession.session_status == status_filter)
    sessions = q.order_by(IvrCallSession.id.desc()).limit(50).all()
    return [serialize_ivr_session(db, s) for s in sessions]


@router.get("/ivr/sessions/{session_code}")
def get_ivr_session(
    session_code: str,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    _ensure_simulator_or_auth(current_user)
    sess = db.query(IvrCallSession).filter(IvrCallSession.session_code == session_code).first()
    if not sess:
        raise HTTPException(status_code=404, detail="IVR session not found")
    if current_user and current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if sess.farmer_id and own and sess.farmer_id != own.id:
            raise HTTPException(status_code=403, detail="Not authorized to inspect another farmer's call session")
    return serialize_ivr_session(db, sess)


# --- Missed Calls & Unified Callback Queue ---
@router.post("/telephony/webhooks/missed-call", status_code=status.HTTP_201_CREATED)
async def api_missed_call_webhook(
    request: Request,
    payload: MissedCallWebhookRequest,
    x_uzhavan_signature: Optional[str] = Header(default=None),
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    raw_body = await request.body()
    settings = get_settings()
    if current_user is None and not settings.DEMO_AUTH_ENABLED:
        if not verify_webhook_signature(raw_body, x_uzhavan_signature):
            record_webhook_event(
                db,
                provider_name=payload.provider_name,
                event_type="missed_call",
                provider_event_id=payload.provider_event_id,
                caller_phone=payload.caller_phone,
                payload=payload.model_dump(),
                signature_valid=False,
            )
            db.commit()
            raise HTTPException(status_code=401, detail="Invalid telephony webhook signature")

    if payload.provider_event_id:
        ev = record_webhook_event(
            db,
            provider_name=payload.provider_name,
            event_type="missed_call",
            provider_event_id=payload.provider_event_id,
            caller_phone=payload.caller_phone,
            payload=payload.model_dump(),
            signature_valid=True,
        )
        if ev is None:
            return {"status": "duplicate_ignored", "provider_event_id": payload.provider_event_id}

    try:
        res = create_callback_request(
            db,
            caller_phone=payload.caller_phone,
            source_channel="missed_call",
            reason_category="missed_call_support",
            notes=payload.notes or f"Missed call received on {payload.called_number or settings.TELEPHONY_MISSED_CALL_NUMBER}",
            priority="high",
            preferred_language=payload.preferred_language,
            idempotency_key=f"mc-evt-{payload.provider_event_id}" if payload.provider_event_id else None,
        )
        return {"status": "duplicate_ignored" if res["duplicate"] else "queued", **res}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/callbacks")
def list_callbacks(
    callback_status: Optional[str] = Query(default=None),
    source_channel: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(CallbackRequest)
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own:
            return []
        q = q.filter(CallbackRequest.farmer_id == own.id)
    elif current_user.role == "buyer":
        own_b = db.query(Buyer).filter(Buyer.user_id == current_user.id).first()
        if not own_b:
            return []
        q = q.filter(CallbackRequest.buyer_id == own_b.id)
    elif current_user.role not in {"fpo_staff", "expert", "admin"}:
        raise HTTPException(status_code=403, detail="Not authorized to list callback queue")

    if callback_status:
        q = q.filter(CallbackRequest.callback_status == callback_status)
    if source_channel:
        q = q.filter(CallbackRequest.source_channel == source_channel)

    rows = q.order_by(CallbackRequest.id.desc()).limit(100).all()
    return [serialize_callback(db, r) for r in rows]


@router.post("/callbacks", status_code=status.HTTP_201_CREATED)
def api_create_callback(
    payload: CallbackRequestCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return create_callback_request(
            db,
            caller_phone=payload.caller_phone,
            source_channel=payload.source_channel,
            reason_category=payload.reason_category,
            notes=payload.notes,
            priority=payload.priority,
            preferred_language=payload.preferred_language,
            idempotency_key=payload.idempotency_key,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/callbacks/{callback_id}/assign")
def api_assign_callback(
    callback_id: int,
    payload: CallbackAssignRequest,
    current_user: User = Depends(require_roles("fpo_staff", "expert", "admin")),
    db: Session = Depends(get_db),
):
    cb = db.query(CallbackRequest).filter(CallbackRequest.id == callback_id).first()
    if not cb:
        raise HTTPException(status_code=404, detail="Callback request not found")
    if payload.officer_id is not None:
        off = db.query(FpoOfficer).filter(FpoOfficer.id == payload.officer_id).first()
        if not off:
            raise HTTPException(status_code=404, detail="FPO Officer not found")
        cb.assigned_officer_id = off.id
    cb.assigned_user_id = payload.assigned_user_id or current_user.id
    if cb.callback_status == "pending":
        cb.callback_status = "assigned"
    if payload.notes:
        cb.notes = f"{cb.notes or ''} | Assigned: {payload.notes}".strip(" |")
    db.commit()
    db.refresh(cb)
    return serialize_callback(db, cb)


@router.put("/callbacks/{callback_id}/status")
def api_update_callback_status(
    callback_id: int,
    payload: CallbackStatusUpdateRequest,
    current_user: User = Depends(require_roles("fpo_staff", "expert", "admin")),
    db: Session = Depends(get_db),
):
    cb = db.query(CallbackRequest).filter(CallbackRequest.id == callback_id).first()
    if not cb:
        raise HTTPException(status_code=404, detail="Callback request not found")
    cb.callback_status = payload.callback_status
    if payload.priority:
        cb.priority = payload.priority
    if payload.notes:
        cb.notes = f"{cb.notes or ''} | {payload.notes}".strip(" |")
    if payload.callback_status == "completed":
        cb.resolved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(cb)
    return serialize_callback(db, cb)


@router.post("/callbacks/{callback_id}/attempts", status_code=status.HTTP_201_CREATED)
def api_log_callback_attempt(
    callback_id: int,
    payload: CallAttemptCreateRequest,
    current_user: User = Depends(require_roles("fpo_staff", "expert", "admin")),
    db: Session = Depends(get_db),
):
    cb = db.query(CallbackRequest).filter(CallbackRequest.id == callback_id).first()
    if not cb:
        raise HTTPException(status_code=404, detail="Callback request not found")
    return record_callback_attempt(
        db,
        cb=cb,
        staff=current_user,
        call_outcome=payload.call_outcome,
        duration_seconds=payload.duration_seconds,
        summary=payload.summary,
        escalate_to_case=payload.escalate_to_case,
    )


# --- SMS Logs & Delivery Webhooks ---
@router.get("/sms/logs")
def list_sms_logs(
    delivery_status: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(SmsMessageLog)
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own:
            return []
        q = q.filter(SmsMessageLog.farmer_id == own.id)
    elif current_user.role == "buyer":
        q = q.filter(SmsMessageLog.user_id == current_user.id)
    elif current_user.role not in {"fpo_staff", "expert", "admin"}:
        raise HTTPException(status_code=403, detail="Not authorized to list SMS logs")

    if delivery_status:
        q = q.filter(SmsMessageLog.delivery_status == delivery_status)
    rows = q.order_by(SmsMessageLog.id.desc()).limit(100).all()
    return [serialize_sms_log(r) for r in rows]


@router.post("/sms/send", status_code=status.HTTP_201_CREATED)
def api_send_sms(
    payload: SmsSendRequest,
    current_user: User = Depends(require_roles("fpo_staff", "expert", "admin")),
    db: Session = Depends(get_db),
):
    identity = lookup_caller(db, payload.recipient_phone)
    res = send_templated_sms(
        db,
        recipient_phone=payload.recipient_phone,
        template_key=payload.template_key,
        language=payload.language,
        message_body=payload.message_body,
        variables=payload.variables,
        farmer_id=identity["farmer"].id if identity["farmer"] else None,
        user_id=identity["user"].id if identity["user"] else None,
        related_entity_type=payload.related_entity_type,
        related_entity_id=payload.related_entity_id,
    )
    db.commit()
    return res


@router.post("/telephony/webhooks/sms-status")
async def api_sms_delivery_webhook(
    request: Request,
    payload: SmsDeliveryWebhookRequest,
    x_uzhavan_signature: Optional[str] = Header(default=None),
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    raw_body = await request.body()
    if current_user is None and not get_settings().DEMO_AUTH_ENABLED:
        if not verify_webhook_signature(raw_body, x_uzhavan_signature):
            raise HTTPException(status_code=401, detail="Invalid webhook signature")

    if payload.provider_event_id:
        ev = record_webhook_event(
            db,
            provider_name=payload.provider_name,
            event_type="sms_status",
            provider_event_id=payload.provider_event_id,
            caller_phone=None,
            payload=payload.model_dump(),
            signature_valid=True,
        )
        if ev is None:
            return {"status": "duplicate_ignored"}

    updated = update_sms_delivery_status(
        db,
        provider_message_id=payload.provider_message_id,
        delivery_status=payload.delivery_status,
        error_message=payload.error_message,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="SMS message ID not found")
    return updated


# --- FPO Multi-Channel Communications Operations Desk ---
@router.get("/fpo/communications/summary")
def fpo_communications_summary(
    current_user: User = Depends(require_roles("fpo_staff", "expert", "admin")),
    db: Session = Depends(get_db),
):
    ivr_total = db.query(func.count(IvrCallSession.id)).scalar() or 0
    ivr_active = (
        db.query(func.count(IvrCallSession.id))
        .filter(IvrCallSession.session_status == "active")
        .scalar()
        or 0
    )
    cb_pending = (
        db.query(func.count(CallbackRequest.id))
        .filter(CallbackRequest.callback_status.in_(["pending", "assigned", "calling", "retry_scheduled", "escalated"]))
        .scalar()
        or 0
    )
    cb_missed_calls = (
        db.query(func.count(CallbackRequest.id))
        .filter(CallbackRequest.source_channel == "missed_call")
        .scalar()
        or 0
    )
    cb_completed = (
        db.query(func.count(CallbackRequest.id))
        .filter(CallbackRequest.callback_status == "completed")
        .scalar()
        or 0
    )
    sms_total = db.query(func.count(SmsMessageLog.id)).scalar() or 0
    open_cases = (
        db.query(func.count(SupportCase.id))
        .filter(SupportCase.status != "Resolved")
        .scalar()
        or 0
    )
    verified_local = (
        db.query(func.count(LocalSupportContact.id))
        .filter(LocalSupportContact.verification_status == "verified", LocalSupportContact.is_active == True)  # noqa: E712
        .scalar()
        or 0
    )
    officers = (
        db.query(FpoOfficer)
        .filter(FpoOfficer.is_active == True)  # noqa: E712
        .order_by(FpoOfficer.id.asc())
        .all()
    )

    return {
        "channel_config": get_telephony_status(),
        "metrics": {
            "total_ivr_calls": ivr_total,
            "active_ivr_calls": ivr_active,
            "pending_callbacks": cb_pending,
            "missed_calls_total": cb_missed_calls,
            "completed_callbacks": cb_completed,
            "sms_logs_total": sms_total,
            "open_support_cases": open_cases,
            "verified_local_contacts": verified_local,
        },
        "officers": [
            {
                "id": o.id,
                "officer_name": o.officer_name,
                "fpo_name": o.fpo_name,
                "district": o.district,
                "phone": o.phone,
                "verification_status": o.verification_status,
                "availability_status": o.availability_status,
            }
            for o in officers
        ],
    }
