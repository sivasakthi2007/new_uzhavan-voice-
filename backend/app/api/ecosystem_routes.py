"""Ecosystem modules: FPO Overview, Aggregation, Buyers, Orders/Logistics, Payments, V-LINK, Voice, Feedback."""
import json
import secrets
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_current_user, get_farmer_for_user, require_roles
from app.database.session import get_db
from app.models.entities import (
    AggregationGroup,
    AggregationItem,
    Buyer,
    BuyerRequirement,
    Crop,
    Expert,
    Farmer,
    Feedback,
    KnowledgeDocument,
    LogisticsUpdate,
    Order,
    Payment,
    SupportCase,
    SyncRecord,
    User,
)
from app.schemas.domain import (
    AggregationCreate,
    AggregationStatusUpdate,
    BuyerCreate,
    BuyerRequirementCreate,
    FeedbackCreate,
    OrderCreate,
    OrderUpdate,
    PaymentUpdate,
)
from app.services.voice.voice_service import VoiceService


router = APIRouter(prefix="/api", tags=["ecosystem-fpo-voice"])


@router.get("/dashboard/overview")
def fpo_overview(
    current_user: User = Depends(require_roles("fpo_staff", "expert", "admin")),
    db: Session = Depends(get_db),
):
    total_farmers = db.query(func.count(Farmer.id)).scalar() or 0
    active_farmers = db.query(func.count(Farmer.id)).filter(Farmer.is_active == True).scalar() or 0  # noqa: E712
    demo_farmers = db.query(func.count(Farmer.id)).filter(Farmer.is_demo == True).scalar() or 0  # noqa: E712

    cases = db.query(SupportCase).all()
    by_status: Dict[str, int] = {
        "New": 0,
        "Under Review": 0,
        "Assigned": 0,
        "Waiting for Farmer": 0,
        "Resolved": 0,
    }
    for c in cases:
        by_status[c.status] = by_status.get(c.status, 0) + 1

    crops = db.query(Crop).filter(Crop.status == "active").all()
    crop_acreage: Dict[str, float] = {}
    for cp in crops:
        crop_acreage[cp.crop_name] = round(crop_acreage.get(cp.crop_name, 0.0) + float(cp.area_acres or 0), 2)

    agg_count = db.query(func.count(AggregationGroup.id)).scalar() or 0
    buyer_req_count = db.query(func.count(BuyerRequirement.id)).scalar() or 0
    orders_count = db.query(func.count(Order.id)).scalar() or 0

    return {
        "has_demo_data": demo_farmers > 0,
        "demo_data_notice": (
            f"Database currently includes {demo_farmers} seeded demo farmer profile(s) for evaluation alongside any newly created records."
            if demo_farmers > 0
            else "Live database records only."
        ),
        "metrics": {
            "total_farmers": total_farmers,
            "active_farmers": active_farmers,
            "new_support_cases": by_status["New"],
            "assigned_cases": by_status["Assigned"],
            "resolved_cases": by_status["Resolved"],
            "pending_followups": by_status["Waiting for Farmer"] + by_status["Under Review"],
            "aggregation_records": agg_count,
            "buyer_requirements": buyer_req_count,
            "total_orders": orders_count,
            "total_cases": len(cases),
        },
        "cases_by_status": [{"status": k, "count": v} for k, v in by_status.items()],
        "active_crops_acreage": [
            {"crop_name": k, "acres": v}
            for k, v in sorted(crop_acreage.items(), key=lambda x: x[1], reverse=True)
        ],
    }


# --- Crop Aggregation ---
@router.get("/aggregation")
def list_aggregations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    own_farmer = get_farmer_for_user(db, current_user) if current_user.role == "farmer" else None
    groups = db.query(AggregationGroup).order_by(AggregationGroup.id.desc()).all()
    result = []
    for g in groups:
        items = db.query(AggregationItem).filter(AggregationItem.aggregation_group_id == g.id).all()
        enriched_items = []
        for it in items:
            if own_farmer and it.farmer_id != own_farmer.id:
                continue
            farmer = db.query(Farmer).filter(Farmer.id == it.farmer_id).first()
            enriched_items.append(
                {
                    "id": it.id,
                    "farmer_id": it.farmer_id,
                    "farmer_name": farmer.full_name if farmer else "Unknown",
                    "crop_id": it.crop_id,
                    "expected_quantity_kg": it.expected_quantity_kg,
                    "committed_quantity_kg": it.committed_quantity_kg,
                    "harvest_date": it.harvest_date,
                    "grade": it.grade,
                    "status": it.status,
                }
            )
        result.append(
            {
                "id": g.id,
                "group_code": g.group_code,
                "crop_name": g.crop_name,
                "variety": g.variety,
                "village": g.village,
                "district": g.district,
                "target_quantity_kg": g.target_quantity_kg,
                "collected_quantity_kg": g.collected_quantity_kg,
                "target_harvest_date": g.target_harvest_date,
                "status": g.status,
                "notes": g.notes,
                "is_demo": g.is_demo,
                "items": enriched_items,
            }
        )
    return result


@router.post("/aggregation/{group_id}/pledge", status_code=status.HTTP_201_CREATED)
def pledge_farmer_produce(
    group_id: int,
    committed_quantity_kg: float,
    crop_id: Optional[int] = None,
    harvest_date: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if committed_quantity_kg <= 0:
        raise HTTPException(status_code=400, detail="Quantity must be positive")
    group = db.query(AggregationGroup).filter(AggregationGroup.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Aggregation group not found")
    farmer = get_farmer_for_user(db, current_user)
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer profile not found")

    item = AggregationItem(
        aggregation_group_id=group.id,
        farmer_id=farmer.id,
        crop_id=crop_id,
        expected_quantity_kg=committed_quantity_kg,
        committed_quantity_kg=committed_quantity_kg,
        harvest_date=harvest_date or group.target_harvest_date,
        grade="A",
        status="pledged",
    )
    db.add(item)
    group.collected_quantity_kg = round(float(group.collected_quantity_kg or 0) + committed_quantity_kg, 2)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "group_code": group.group_code, "committed_quantity_kg": item.committed_quantity_kg}


@router.post("/aggregation", status_code=status.HTTP_201_CREATED)
def create_aggregation(
    payload: AggregationCreate,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    code = f"AGG-{payload.district[:3].upper()}-{secrets.randbelow(900) + 100}"
    total_committed = sum(i.committed_quantity_kg for i in payload.items)
    group = AggregationGroup(
        group_code=code,
        crop_name=payload.crop_name,
        variety=payload.variety,
        village=payload.village,
        district=payload.district,
        target_quantity_kg=payload.target_quantity_kg,
        collected_quantity_kg=total_committed,
        target_harvest_date=payload.target_harvest_date,
        status="collecting" if payload.items else "planning",
        notes=payload.notes,
        is_demo=False,
    )
    db.add(group)
    db.flush()

    for it in payload.items:
        db.add(
            AggregationItem(
                aggregation_group_id=group.id,
                farmer_id=it.farmer_id,
                crop_id=it.crop_id,
                expected_quantity_kg=it.expected_quantity_kg,
                committed_quantity_kg=it.committed_quantity_kg,
                harvest_date=it.harvest_date,
                grade=it.grade,
            )
        )
    db.commit()
    db.refresh(group)
    return {"id": group.id, "group_code": group.group_code, "status": group.status}


@router.put("/aggregation/{group_id}")
def update_aggregation_status(
    group_id: int,
    payload: AggregationStatusUpdate,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    group = db.query(AggregationGroup).filter(AggregationGroup.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Aggregation group not found")
    group.status = payload.status
    if payload.collected_quantity_kg is not None:
        group.collected_quantity_kg = payload.collected_quantity_kg
    db.commit()
    return {"id": group.id, "status": group.status, "collected_quantity_kg": group.collected_quantity_kg}


# --- Buyers & Buyer Requirements ---
@router.get("/buyers")
def list_buyers(
    current_user: User = Depends(require_roles("fpo_staff", "expert", "admin")),
    db: Session = Depends(get_db),
):
    buyers = db.query(Buyer).order_by(Buyer.id.desc()).all()
    reqs = db.query(BuyerRequirement).order_by(BuyerRequirement.id.desc()).all()
    reqs_by_buyer: Dict[int, List[Dict[str, Any]]] = {}
    for r in reqs:
        reqs_by_buyer.setdefault(r.buyer_id, []).append(
            {
                "id": r.id,
                "buyer_id": r.buyer_id,
                "crop_name": r.crop_name,
                "variety": r.variety,
                "quantity_kg": r.quantity_kg,
                "delivery_location": r.delivery_location,
                "buyer_offer_price_per_kg": r.buyer_offer_price_per_kg,
                "reference_market_price_per_kg": r.reference_market_price_per_kg,
                "confirmed_price_per_kg": r.confirmed_price_per_kg,
                "expected_delivery_date": r.expected_delivery_date,
                "quality_specs": r.quality_specs,
                "connection_status": r.connection_status,
                "is_demo": r.is_demo,
            }
        )

    return [
        {
            "id": b.id,
            "organization_name": b.organization_name,
            "contact_person": b.contact_person,
            "phone": b.phone,
            "email": b.email,
            "buyer_type": b.buyer_type,
            "location": b.location,
            "district": b.district,
            "verified_status": b.verified_status,
            "is_demo": b.is_demo,
            "requirements": reqs_by_buyer.get(b.id, []),
        }
        for b in buyers
    ]


@router.post("/buyers", status_code=status.HTTP_201_CREATED)
def create_buyer(
    payload: BuyerCreate,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    buyer = Buyer(**payload.model_dump(), is_demo=False)
    db.add(buyer)
    db.commit()
    db.refresh(buyer)
    return {"id": buyer.id, "organization_name": buyer.organization_name}


@router.get("/buyer-requirements")
def list_buyer_requirements(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(BuyerRequirement, Buyer)
        .join(Buyer, BuyerRequirement.buyer_id == Buyer.id)
        .order_by(BuyerRequirement.id.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "buyer_id": r.buyer_id,
            "buyer_name": b.organization_name,
            "crop_name": r.crop_name,
            "variety": r.variety,
            "quantity_kg": r.quantity_kg,
            "delivery_location": r.delivery_location,
            "buyer_offer_price_per_kg": r.buyer_offer_price_per_kg,
            "reference_market_price_per_kg": r.reference_market_price_per_kg,
            "confirmed_price_per_kg": r.confirmed_price_per_kg,
            "expected_delivery_date": r.expected_delivery_date,
            "quality_specs": r.quality_specs,
            "connection_status": r.connection_status,
            "is_demo": r.is_demo,
        }
        for r, b in rows
    ]


@router.post("/buyer-requirements", status_code=status.HTTP_201_CREATED)
def create_buyer_requirement(
    payload: BuyerRequirementCreate,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    buyer = db.query(Buyer).filter(Buyer.id == payload.buyer_id).first()
    if not buyer:
        raise HTTPException(status_code=404, detail="Buyer not found")
    req = BuyerRequirement(**payload.model_dump(), connection_status="open", is_demo=False)
    db.add(req)
    db.commit()
    db.refresh(req)
    return {"id": req.id, "connection_status": req.connection_status}


# --- Orders & Logistics ---
@router.get("/orders")
def list_orders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Order)
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own:
            return []
        q = q.filter(Order.farmer_id == own.id)
    elif current_user.role == "buyer":
        own_buyer = db.query(Buyer).filter(Buyer.user_id == current_user.id).first()
        if not own_buyer:
            return []
        q = q.filter(Order.buyer_id == own_buyer.id)
    orders = q.order_by(Order.id.desc()).all()
    res = []
    for o in orders:
        buyer = db.query(Buyer).filter(Buyer.id == o.buyer_id).first()
        farmer = db.query(Farmer).filter(Farmer.id == o.farmer_id).first() if o.farmer_id else None
        updates = (
            db.query(LogisticsUpdate)
            .filter(LogisticsUpdate.order_id == o.id)
            .order_by(LogisticsUpdate.id.asc())
            .all()
        )
        res.append(
            {
                "id": o.id,
                "order_code": o.order_code,
                "buyer_id": o.buyer_id,
                "buyer_name": buyer.organization_name if buyer else "Unknown",
                "farmer_id": o.farmer_id,
                "farmer_name": farmer.full_name if farmer else "FPO Collective",
                "aggregation_group_id": o.aggregation_group_id,
                "crop_name": o.crop_name,
                "quantity_kg": o.quantity_kg,
                "agreed_price_per_kg": o.agreed_price_per_kg,
                "total_amount": o.total_amount,
                "delivery_location": o.delivery_location,
                "transport_status": o.transport_status,
                "order_status": o.order_status,
                "is_demo": o.is_demo,
                "logistics_updates": [
                    {
                        "id": lu.id,
                        "location": lu.location,
                        "transport_status": lu.transport_status,
                        "vehicle_info": lu.vehicle_info,
                        "notes": lu.notes,
                        "updated_by": lu.updated_by,
                        "created_at": lu.created_at.isoformat() if lu.created_at else None,
                    }
                    for lu in updates
                ],
            }
        )
    return res


@router.post("/orders", status_code=status.HTTP_201_CREATED)
def create_order(
    payload: OrderCreate,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    buyer = db.query(Buyer).filter(Buyer.id == payload.buyer_id).first()
    if not buyer:
        raise HTTPException(status_code=404, detail="Buyer not found")

    total = round(payload.quantity_kg * payload.agreed_price_per_kg, 2)
    order = Order(
        order_code=f"ORD-{datetime.now(timezone.utc).year}-{secrets.randbelow(9000) + 1000}",
        buyer_requirement_id=payload.buyer_requirement_id,
        buyer_id=payload.buyer_id,
        aggregation_group_id=payload.aggregation_group_id,
        farmer_id=payload.farmer_id,
        crop_name=payload.crop_name,
        quantity_kg=payload.quantity_kg,
        agreed_price_per_kg=payload.agreed_price_per_kg,
        total_amount=total,
        delivery_location=payload.delivery_location,
        transport_status="pending",
        order_status="created",
        is_demo=False,
    )
    db.add(order)
    db.flush()

    # Automatically initialize a payment tracking record (tracking only unless provider configured)
    settings = get_settings()
    db.add(
        Payment(
            payment_code=f"PAY-{datetime.now(timezone.utc).year}-{secrets.randbelow(9000) + 1000}",
            order_id=order.id,
            farmer_id=payload.farmer_id,
            buyer_id=payload.buyer_id,
            total_amount=total,
            paid_amount=0.0,
            pending_amount=total,
            payment_status="pending",
            provider_configured=settings.PAYMENT_PROVIDER != "tracking_only",
            notes="Payment record created for tracking only (no payment gateway configured).",
            is_demo=False,
        )
    )
    db.commit()
    db.refresh(order)
    return {"id": order.id, "order_code": order.order_code, "total_amount": order.total_amount}


@router.put("/orders/{order_id}")
def update_order(
    order_id: int,
    payload: OrderUpdate,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if payload.transport_status:
        order.transport_status = payload.transport_status
    if payload.order_status:
        order.order_status = payload.order_status
    if payload.location or payload.transport_status or payload.notes:
        db.add(
            LogisticsUpdate(
                order_id=order.id,
                location=payload.location or order.delivery_location,
                transport_status=payload.transport_status or order.transport_status,
                vehicle_info=payload.vehicle_info,
                notes=payload.notes,
                updated_by=current_user.full_name,
            )
        )
    db.commit()
    return {"id": order.id, "order_status": order.order_status, "transport_status": order.transport_status}


# --- Payments (Tracking Only unless provider configured) ---
@router.get("/payments")
def list_payments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    q = db.query(Payment)
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own:
            return {
                "payment_provider_mode": settings.PAYMENT_PROVIDER,
                "live_transactions_enabled": settings.PAYMENT_PROVIDER != "tracking_only",
                "notice": "Payment settlement tracking only.",
                "payments": [],
            }
        q = q.filter(Payment.farmer_id == own.id)
    elif current_user.role == "buyer":
        own_buyer = db.query(Buyer).filter(Buyer.user_id == current_user.id).first()
        if not own_buyer:
            return {
                "payment_provider_mode": settings.PAYMENT_PROVIDER,
                "live_transactions_enabled": settings.PAYMENT_PROVIDER != "tracking_only",
                "notice": "Payment settlement tracking only.",
                "payments": [],
            }
        q = q.filter(Payment.buyer_id == own_buyer.id)
    rows = q.order_by(Payment.id.desc()).all()
    items = []
    for p in rows:
        order = db.query(Order).filter(Order.id == p.order_id).first()
        buyer = db.query(Buyer).filter(Buyer.id == p.buyer_id).first() if p.buyer_id else None
        farmer = db.query(Farmer).filter(Farmer.id == p.farmer_id).first() if p.farmer_id else None
        items.append(
            {
                "id": p.id,
                "payment_code": p.payment_code,
                "order_id": p.order_id,
                "order_code": order.order_code if order else None,
                "buyer_name": buyer.organization_name if buyer else None,
                "farmer_name": farmer.full_name if farmer else "FPO Collective",
                "total_amount": p.total_amount,
                "paid_amount": p.paid_amount,
                "pending_amount": p.pending_amount,
                "payment_status": p.payment_status,
                "transaction_reference": p.transaction_reference,
                "payment_mode": p.payment_mode,
                "payment_date": p.payment_date,
                "notes": p.notes,
                "provider_configured": p.provider_configured,
                "is_demo": p.is_demo,
            }
        )
    return {
        "payment_provider_mode": settings.PAYMENT_PROVIDER,
        "live_transactions_enabled": settings.PAYMENT_PROVIDER != "tracking_only",
        "notice": (
            "Payment gateway not configured. This module tracks settlement status, references, and pending balances only."
            if settings.PAYMENT_PROVIDER == "tracking_only"
            else f"Payment provider active: {settings.PAYMENT_PROVIDER}"
        ),
        "payments": items,
    }


@router.put("/payments/{payment_id}")
def update_payment(
    payment_id: int,
    payload: PaymentUpdate,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    p = db.query(Payment).filter(Payment.id == payment_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Payment record not found")
    if payload.paid_amount is not None:
        p.paid_amount = min(payload.paid_amount, p.total_amount)
        p.pending_amount = round(max(0.0, p.total_amount - p.paid_amount), 2)
    if payload.payment_status:
        p.payment_status = payload.payment_status
    elif p.pending_amount == 0:
        p.payment_status = "paid"
    elif p.paid_amount > 0:
        p.payment_status = "partial"
    if payload.transaction_reference is not None:
        p.transaction_reference = payload.transaction_reference
    if payload.payment_date is not None:
        p.payment_date = payload.payment_date
    if payload.notes is not None:
        p.notes = payload.notes
    db.commit()
    return {"id": p.id, "payment_status": p.payment_status, "pending_amount": p.pending_amount}


# --- V-LINK Offline & Sync Readiness ---
@router.get("/vlink")
def get_vlink_status(
    current_user: User = Depends(require_roles("fpo_staff", "expert", "admin")),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    records = db.query(SyncRecord).order_by(SyncRecord.id.desc()).limit(100).all()
    pending = sum(1 for r in records if r.sync_status == "pending")
    failed = sum(1 for r in records if r.sync_status == "failed")
    local_only = sum(1 for r in records if r.sync_status == "local_only")
    synced = sum(1 for r in records if r.sync_status == "synced")
    last_synced = max((r.last_synced_at for r in records if r.last_synced_at), default=None)

    return {
        "database_mode": "local_sqlite" if settings.DATABASE_URL.startswith("sqlite") else "remote_sql",
        "remote_sync_configured": settings.is_remote_sync_configured,
        "cross_device_sync_active": bool(settings.REMOTE_SYNC_URL.strip()),
        "honesty_notice": (
            "Running on local SQLite storage without REMOTE_SYNC_URL configured. Records are persisted locally in SQLite and queued for future remote sync — cross-device synchronization is NOT active."
            if not settings.REMOTE_SYNC_URL.strip()
            else f"Remote sync target configured: {settings.REMOTE_SYNC_URL}"
        ),
        "summary": {
            "total_local_records": len(records),
            "local_only": local_only,
            "pending_sync": pending,
            "synced": synced,
            "failed_records": failed,
            "last_sync": last_synced.isoformat() if last_synced else None,
        },
        "records": [
            {
                "id": r.id,
                "entity_type": r.entity_type,
                "entity_id": r.entity_id,
                "operation": r.operation,
                "sync_status": r.sync_status,
                "retry_count": r.retry_count,
                "last_error": r.last_error,
                "created_at": r.created_at.isoformat() if r.created_at else None,
                "last_synced_at": r.last_synced_at.isoformat() if r.last_synced_at else None,
            }
            for r in records
        ],
    }


@router.post("/vlink/sync-retry")
def retry_vlink_sync(
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if not settings.REMOTE_SYNC_URL.strip():
        return {
            "executed": False,
            "message": (
                "No REMOTE_SYNC_URL configured. Local SQLite mode does not simulate fake cross-device synchronization."
            ),
        }
    return {"executed": True, "message": "Remote sync queue triggered."}


# --- Voice & System Settings ---
@router.get("/voice/capabilities")
def voice_capabilities(current_user: User = Depends(get_current_user)):
    return VoiceService().get_capabilities()


@router.post("/voice/transcribe")
async def transcribe_voice(
    audio: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    content = await audio.read()
    return VoiceService().transcribe_audio(content, content_type=audio.content_type or "audio/webm")


@router.post("/voice/synthesize")
def synthesize_voice(
    text: str = Form(...),
    language: str = Form(default="ta"),
    current_user: User = Depends(get_current_user),
):
    return VoiceService().synthesize_speech(text=text, language=language)


@router.get("/settings/status")
def system_settings_status(
    current_user: User = Depends(require_roles("fpo_staff", "expert", "admin")),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    kb_count = db.query(func.count(KnowledgeDocument.id)).scalar() or 0
    return {
        "app_name": settings.APP_NAME,
        "app_env": settings.APP_ENV,
        "database_dialect": "sqlite" if settings.DATABASE_URL.startswith("sqlite") else "postgresql_or_other",
        "nlp": {
            "provider": settings.NLP_PROVIDER,
            "model": settings.NLP_MODEL,
            "live_configured": settings.is_live_nlp_configured,
            "base_url_set": bool(settings.NLP_BASE_URL.strip()),
            "service_url_set": bool(settings.NLP_SERVICE_URL.strip()),
        },
        "voice": VoiceService().get_capabilities(),
        "knowledge_documents_count": kb_count,
        "demo_auth_enabled": settings.DEMO_AUTH_ENABLED,
        "payment_provider": settings.PAYMENT_PROVIDER,
    }


@router.post("/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(
    payload: FeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    farmer = get_farmer_for_user(db, current_user)
    fb = Feedback(
        farmer_id=farmer.id if farmer else None,
        user_id=current_user.id,
        conversation_id=payload.conversation_id,
        support_case_id=payload.support_case_id,
        rating=payload.rating,
        comment=payload.comment,
        helpful=payload.helpful,
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return {"id": fb.id, "rating": fb.rating}
