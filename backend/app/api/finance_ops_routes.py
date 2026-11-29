"""P0-C Actual Net Return Calculator API (Gross - Expenses = Estimated/Actual Net Return)."""
import secrets
from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_current_user, get_farmer_for_user, require_roles
from app.database.session import get_db
from app.models.entities import (
    Buyer,
    BuyerRequirement,
    Farmer,
    FarmerSettlement,
    Order,
    OrderCostBreakdown,
    Payment,
    PaymentReminder,
    PaymentTransaction,
    PreOrderBooking,
    User,
)
from app.schemas.domain import (
    FarmerSettlementPlanRequest,
    NetReturnPreviewRequest,
    NetReturnUpdate,
    PaymentReminderCreate,
    PaymentTransactionCreate,
)
from app.services.audit_service import record_audit_log


router = APIRouter(prefix="/api", tags=["net-return-calculator"])


def compute_net_return_metrics(
    quantity_kg: float,
    final_price_per_kg: float,
    est_transport: float,
    est_loading: float,
    est_commission: float,
    est_storage: float,
    est_wastage: float,
    est_other: float,
    act_transport: float,
    act_loading: float,
    act_commission: float,
    act_storage: float,
    wastage_kg: float,
    act_wastage_cost: float | None,
    act_other: float,
    reference_market_price_per_kg: float | None = None,
    buyer_offer_price_per_kg: float | None = None,
) -> Dict[str, Any]:
    if wastage_kg > quantity_kg:
        raise HTTPException(
            status_code=400,
            detail=f"Wastage quantity ({wastage_kg} kg) cannot exceed order quantity ({quantity_kg} kg).",
        )

    gross = round(quantity_kg * final_price_per_kg, 2)
    derived_wastage_cost = (
        round(act_wastage_cost, 2) if act_wastage_cost is not None else round(wastage_kg * final_price_per_kg, 2)
    )

    est_total = round(est_transport + est_loading + est_commission + est_storage + est_wastage + est_other, 2)
    act_total = round(act_transport + act_loading + act_commission + act_storage + derived_wastage_cost + act_other, 2)

    est_net = round(gross - est_total, 2)
    act_net = round(gross - act_total, 2)
    net_realized_per_kg = round(act_net / quantity_kg, 2) if quantity_kg > 0 else 0.0

    mkt_gross = round(quantity_kg * reference_market_price_per_kg, 2) if reference_market_price_per_kg else None
    gain_vs_mkt = round(gross - mkt_gross, 2) if mkt_gross is not None else None

    return {
        "billable_quantity_kg": quantity_kg,
        "reference_market_price_per_kg": reference_market_price_per_kg,
        "buyer_offer_price_per_kg": buyer_offer_price_per_kg,
        "final_agreed_price_per_kg": final_price_per_kg,
        "gross_selling_value": gross,
        "market_reference_gross_value": mkt_gross,
        "price_advantage_vs_market": gain_vs_mkt,
        "estimated_total_expenses": est_total,
        "estimated_net_return": est_net,
        "actual_wastage_cost": derived_wastage_cost,
        "actual_total_expenses": act_total,
        "actual_net_return": act_net,
        "net_realized_per_kg": net_realized_per_kg,
        "itemised_expenses": [
            {"key": "transport", "label": "Transport Cost", "estimated": est_transport, "actual": act_transport},
            {"key": "loading", "label": "Loading & Unloading Cost", "estimated": est_loading, "actual": act_loading},
            {"key": "commission", "label": "Commission / FPO Fee", "estimated": est_commission, "actual": act_commission},
            {"key": "storage", "label": "Storage Cost", "estimated": est_storage, "actual": act_storage},
            {
                "key": "wastage",
                "label": f"Wastage / Rejection ({wastage_kg} kg)",
                "estimated": est_wastage,
                "actual": derived_wastage_cost,
            },
            {"key": "other", "label": "Other Expenses", "estimated": est_other, "actual": act_other},
        ],
    }


def _serialize_breakdown(db: Session, order: Order, bd: OrderCostBreakdown | None) -> Dict[str, Any]:
    req = (
        db.query(BuyerRequirement).filter(BuyerRequirement.id == order.buyer_requirement_id).first()
        if order.buyer_requirement_id
        else None
    )
    booking = db.query(PreOrderBooking).filter(PreOrderBooking.converted_order_id == order.id).first()
    ref_price = (
        bd.reference_market_price_per_kg
        if bd and bd.reference_market_price_per_kg is not None
        else (req.reference_market_price_per_kg if req else (booking.reference_market_price_per_kg if booking else None))
    )
    offer_price = (
        bd.buyer_offer_price_per_kg
        if bd and bd.buyer_offer_price_per_kg is not None
        else (req.buyer_offer_price_per_kg if req else (booking.initial_offer_price_per_kg if booking else None))
    )

    if not bd:
        calc = compute_net_return_metrics(
            quantity_kg=order.quantity_kg,
            final_price_per_kg=order.agreed_price_per_kg,
            est_transport=0.0,
            est_loading=0.0,
            est_commission=0.0,
            est_storage=0.0,
            est_wastage=0.0,
            est_other=0.0,
            act_transport=0.0,
            act_loading=0.0,
            act_commission=0.0,
            act_storage=0.0,
            wastage_kg=0.0,
            act_wastage_cost=0.0,
            act_other=0.0,
            reference_market_price_per_kg=ref_price,
            buyer_offer_price_per_kg=offer_price,
        )
        return {
            "order_id": order.id,
            "order_code": order.order_code,
            "crop_name": order.crop_name,
            "is_finalized": False,
            "notes": None,
            **calc,
        }

    calc = compute_net_return_metrics(
        quantity_kg=bd.billable_quantity_kg,
        final_price_per_kg=bd.final_agreed_price_per_kg,
        est_transport=bd.estimated_transport_cost,
        est_loading=bd.estimated_loading_cost,
        est_commission=bd.estimated_commission_cost,
        est_storage=bd.estimated_storage_cost,
        est_wastage=bd.estimated_wastage_cost,
        est_other=bd.estimated_other_expenses,
        act_transport=bd.actual_transport_cost,
        act_loading=bd.actual_loading_cost,
        act_commission=bd.actual_commission_cost,
        act_storage=bd.actual_storage_cost,
        wastage_kg=bd.wastage_kg,
        act_wastage_cost=bd.actual_wastage_cost,
        act_other=bd.actual_other_expenses,
        reference_market_price_per_kg=bd.reference_market_price_per_kg or ref_price,
        buyer_offer_price_per_kg=bd.buyer_offer_price_per_kg or offer_price,
    )
    return {
        "id": bd.id,
        "order_id": order.id,
        "order_code": order.order_code,
        "crop_name": order.crop_name,
        "is_finalized": bd.is_finalized,
        "notes": bd.notes,
        "estimated_transport_cost": bd.estimated_transport_cost,
        "estimated_loading_cost": bd.estimated_loading_cost,
        "estimated_commission_cost": bd.estimated_commission_cost,
        "estimated_storage_cost": bd.estimated_storage_cost,
        "estimated_wastage_cost": bd.estimated_wastage_cost,
        "estimated_other_expenses": bd.estimated_other_expenses,
        "actual_transport_cost": bd.actual_transport_cost,
        "actual_loading_cost": bd.actual_loading_cost,
        "actual_commission_cost": bd.actual_commission_cost,
        "actual_storage_cost": bd.actual_storage_cost,
        "wastage_kg": bd.wastage_kg,
        "actual_other_expenses": bd.actual_other_expenses,
        **calc,
    }


@router.post("/net-return/preview")
def preview_net_return(
    payload: NetReturnPreviewRequest,
    current_user: User = Depends(get_current_user),
):
    return compute_net_return_metrics(
        quantity_kg=payload.quantity_kg,
        final_price_per_kg=payload.final_agreed_price_per_kg,
        est_transport=payload.estimated_transport_cost,
        est_loading=payload.estimated_loading_cost,
        est_commission=payload.estimated_commission_cost,
        est_storage=payload.estimated_storage_cost,
        est_wastage=payload.estimated_wastage_cost,
        est_other=payload.estimated_other_expenses,
        act_transport=payload.actual_transport_cost,
        act_loading=payload.actual_loading_cost,
        act_commission=payload.actual_commission_cost,
        act_storage=payload.actual_storage_cost,
        wastage_kg=payload.wastage_kg,
        act_wastage_cost=payload.actual_wastage_cost,
        act_other=payload.actual_other_expenses,
        reference_market_price_per_kg=payload.reference_market_price_per_kg,
        buyer_offer_price_per_kg=payload.buyer_offer_price_per_kg,
    )


@router.get("/orders/{order_id}/net-return")
def get_order_net_return(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own or order.farmer_id != own.id:
            raise HTTPException(status_code=403, detail="Not authorized to view this order's net return")
    bd = db.query(OrderCostBreakdown).filter(OrderCostBreakdown.order_id == order.id).first()
    return _serialize_breakdown(db, order, bd)


@router.put("/orders/{order_id}/net-return")
def save_order_net_return(
    order_id: int,
    payload: NetReturnUpdate,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    req = (
        db.query(BuyerRequirement).filter(BuyerRequirement.id == order.buyer_requirement_id).first()
        if order.buyer_requirement_id
        else None
    )
    booking = db.query(PreOrderBooking).filter(PreOrderBooking.converted_order_id == order.id).first()
    calc = compute_net_return_metrics(
        quantity_kg=order.quantity_kg,
        final_price_per_kg=order.agreed_price_per_kg,
        est_transport=payload.estimated_transport_cost,
        est_loading=payload.estimated_loading_cost,
        est_commission=payload.estimated_commission_cost,
        est_storage=payload.estimated_storage_cost,
        est_wastage=payload.estimated_wastage_cost,
        est_other=payload.estimated_other_expenses,
        act_transport=payload.actual_transport_cost,
        act_loading=payload.actual_loading_cost,
        act_commission=payload.actual_commission_cost,
        act_storage=payload.actual_storage_cost,
        wastage_kg=payload.wastage_kg,
        act_wastage_cost=payload.actual_wastage_cost,
        act_other=payload.actual_other_expenses,
        reference_market_price_per_kg=(
            req.reference_market_price_per_kg if req else (booking.reference_market_price_per_kg if booking else None)
        ),
        buyer_offer_price_per_kg=(
            req.buyer_offer_price_per_kg if req else (booking.initial_offer_price_per_kg if booking else None)
        ),
    )

    bd = db.query(OrderCostBreakdown).filter(OrderCostBreakdown.order_id == order.id).first()
    if not bd:
        bd = OrderCostBreakdown(order_id=order.id, farmer_id=order.farmer_id, is_demo=False)
        db.add(bd)

    bd.reference_market_price_per_kg = calc["reference_market_price_per_kg"]
    bd.buyer_offer_price_per_kg = calc["buyer_offer_price_per_kg"]
    bd.final_agreed_price_per_kg = order.agreed_price_per_kg
    bd.billable_quantity_kg = order.quantity_kg
    bd.gross_selling_value = calc["gross_selling_value"]

    bd.estimated_transport_cost = payload.estimated_transport_cost
    bd.estimated_loading_cost = payload.estimated_loading_cost
    bd.estimated_commission_cost = payload.estimated_commission_cost
    bd.estimated_storage_cost = payload.estimated_storage_cost
    bd.estimated_wastage_cost = payload.estimated_wastage_cost
    bd.estimated_other_expenses = payload.estimated_other_expenses
    bd.estimated_total_expenses = calc["estimated_total_expenses"]
    bd.estimated_net_return = calc["estimated_net_return"]

    bd.actual_transport_cost = payload.actual_transport_cost
    bd.actual_loading_cost = payload.actual_loading_cost
    bd.actual_commission_cost = payload.actual_commission_cost
    bd.actual_storage_cost = payload.actual_storage_cost
    bd.wastage_kg = payload.wastage_kg
    bd.actual_wastage_cost = calc["actual_wastage_cost"]
    bd.actual_other_expenses = payload.actual_other_expenses
    bd.actual_total_expenses = calc["actual_total_expenses"]
    bd.actual_net_return = calc["actual_net_return"]
    bd.is_finalized = payload.is_finalized
    bd.notes = payload.notes

    record_audit_log(
        db,
        entity_type="order_cost_breakdown",
        entity_id=order.id,
        action="net_return_calculated",
        actor=current_user,
        details={
            "gross": calc["gross_selling_value"],
            "actual_total_expenses": calc["actual_total_expenses"],
            "actual_net_return": calc["actual_net_return"],
        },
    )
    db.commit()
    db.refresh(bd)
    return _serialize_breakdown(db, order, bd)


# --- P0-D: Payment Settlement Reconciliation, Ledger & Reminders ---
def _build_settlement_statement(db: Session, payment: Payment) -> Dict[str, Any]:
    settings = get_settings()
    order = db.query(Order).filter(Order.id == payment.order_id).first()
    buyer = db.query(Buyer).filter(Buyer.id == payment.buyer_id).first() if payment.buyer_id else None
    bd = db.query(OrderCostBreakdown).filter(OrderCostBreakdown.order_id == payment.order_id).first()

    txs = (
        db.query(PaymentTransaction)
        .filter(PaymentTransaction.payment_id == payment.id)
        .order_by(PaymentTransaction.id.asc())
        .all()
    )
    settlements = (
        db.query(FarmerSettlement)
        .filter(FarmerSettlement.payment_id == payment.id)
        .order_by(FarmerSettlement.id.asc())
        .all()
    )
    reminders = (
        db.query(PaymentReminder)
        .filter(PaymentReminder.payment_id == payment.id)
        .order_by(PaymentReminder.id.desc())
        .all()
    )

    buyer_received = round(sum(t.amount for t in txs if t.direction == "buyer_to_fpo"), 2)
    # Keep compatibility with legacy seed payments where initial paid_amount existed before tx rows
    effective_buyer_received = buyer_received if buyer_received > 0 else payment.paid_amount
    buyer_pending = round(max(0.0, payment.total_amount - effective_buyer_received), 2)

    farmer_disbursed = round(sum(t.amount for t in txs if t.direction == "fpo_to_farmer"), 2)

    settlement_rows = []
    for fs in settlements:
        farmer = db.query(Farmer).filter(Farmer.id == fs.farmer_id).first()
        settlement_rows.append(
            {
                "id": fs.id,
                "farmer_id": fs.farmer_id,
                "farmer_name": farmer.full_name if farmer else "Unknown",
                "allocated_quantity_kg": fs.allocated_quantity_kg,
                "gross_share_amount": fs.gross_share_amount,
                "deducted_expenses_amount": fs.deducted_expenses_amount,
                "net_payable_amount": fs.net_payable_amount,
                "paid_to_farmer_amount": fs.paid_to_farmer_amount,
                "pending_farmer_amount": fs.pending_farmer_amount,
                "settlement_status": fs.settlement_status,
                "notes": fs.notes,
            }
        )

    return {
        "payment_id": payment.id,
        "payment_code": payment.payment_code,
        "order_id": payment.order_id,
        "order_code": order.order_code if order else None,
        "crop_name": order.crop_name if order else None,
        "buyer_name": buyer.organization_name if buyer else None,
        "payment_provider_mode": settings.PAYMENT_PROVIDER,
        "live_transactions_enabled": settings.PAYMENT_PROVIDER != "tracking_only",
        "notice": (
            "Settlement tracking ledger only — live payment gateway is NOT configured."
            if settings.PAYMENT_PROVIDER == "tracking_only"
            else f"Live payment gateway active: {settings.PAYMENT_PROVIDER}"
        ),
        "payment_status": payment.payment_status,
        "buyer_inward_summary": {
            "agreed_order_total": payment.total_amount,
            "received_from_buyer": effective_buyer_received,
            "pending_from_buyer": buyer_pending,
        },
        "fpo_outward_summary": {
            "total_farmer_net_payable": round(sum(s.net_payable_amount for s in settlements), 2),
            "disbursed_to_farmers": farmer_disbursed,
            "pending_to_farmers": round(sum(s.pending_farmer_amount for s in settlements), 2),
        },
        "net_return": _serialize_breakdown(db, order, bd) if order else None,
        "farmer_settlements": settlement_rows,
        "transaction_history": [
            {
                "id": t.id,
                "tx_code": t.tx_code,
                "direction": t.direction,
                "farmer_id": t.farmer_id,
                "payment_stage": t.payment_stage,
                "amount": t.amount,
                "payment_mode": t.payment_mode,
                "transaction_reference": t.transaction_reference,
                "payment_date": t.payment_date,
                "recorded_by_name": t.recorded_by_name,
                "notes": t.notes,
            }
            for t in txs
        ],
        "reminders": [
            {
                "id": r.id,
                "target_role": r.target_role,
                "amount_due": r.amount_due,
                "due_date": r.due_date,
                "message": r.message,
                "reminder_status": r.reminder_status,
                "created_by_name": r.created_by_name,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in reminders
        ],
    }


@router.get("/payments/{payment_id}/statement")
def get_payment_settlement_statement(
    payment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment record not found")
    if current_user.role == "buyer":
        own_buyer = db.query(Buyer).filter(Buyer.user_id == current_user.id).first()
        if not own_buyer or payment.buyer_id != own_buyer.id:
            raise HTTPException(status_code=403, detail="Not authorized to record payment on another buyer's order")
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        has_settlement = (
            db.query(FarmerSettlement)
            .filter(FarmerSettlement.payment_id == payment.id, FarmerSettlement.farmer_id == own.id)
            .first()
            if own
            else None
        )
        if not own or (payment.farmer_id != own.id and not has_settlement):
            raise HTTPException(status_code=403, detail="Not authorized to view this settlement statement")
    elif current_user.role == "buyer":
        own_buyer = db.query(Buyer).filter(Buyer.user_id == current_user.id).first()
        if not own_buyer or payment.buyer_id != own_buyer.id:
            raise HTTPException(status_code=403, detail="Not authorized to view another buyer's settlement statement")
    return _build_settlement_statement(db, payment)


@router.put("/payments/{payment_id}/farmer-settlements")
def allocate_farmer_settlements(
    payment_id: int,
    payload: FarmerSettlementPlanRequest,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment record not found")
    if current_user.role == "buyer":
        own_buyer = db.query(Buyer).filter(Buyer.user_id == current_user.id).first()
        if not own_buyer or payment.buyer_id != own_buyer.id:
            raise HTTPException(status_code=403, detail="Not authorized to record payment on another buyer's order")

    total_net = sum(max(0.0, s.gross_share_amount - s.deducted_expenses_amount) for s in payload.settlements)
    if total_net > payment.total_amount + 0.01:
        raise HTTPException(
            status_code=400,
            detail=f"Farmer settlement net total (₹{total_net}) exceeds order payable total (₹{payment.total_amount}).",
        )

    for s in payload.settlements:
        net_payable = round(max(0.0, s.gross_share_amount - s.deducted_expenses_amount), 2)
        existing = (
            db.query(FarmerSettlement)
            .filter(FarmerSettlement.payment_id == payment.id, FarmerSettlement.farmer_id == s.farmer_id)
            .first()
        )
        if existing:
            if net_payable < existing.paid_to_farmer_amount:
                raise HTTPException(
                    status_code=400,
                    detail=f"Cannot reduce net payable (₹{net_payable}) below already paid (₹{existing.paid_to_farmer_amount}) for farmer {s.farmer_id}.",
                )
            existing.allocated_quantity_kg = s.allocated_quantity_kg
            existing.gross_share_amount = round(s.gross_share_amount, 2)
            existing.deducted_expenses_amount = round(s.deducted_expenses_amount, 2)
            existing.net_payable_amount = net_payable
            existing.pending_farmer_amount = round(max(0.0, net_payable - existing.paid_to_farmer_amount), 2)
            existing.settlement_status = (
                "paid" if existing.pending_farmer_amount == 0 and net_payable > 0 else ("partial" if existing.paid_to_farmer_amount > 0 else "pending")
            )
            existing.notes = s.notes
        else:
            db.add(
                FarmerSettlement(
                    payment_id=payment.id,
                    order_id=payment.order_id,
                    farmer_id=s.farmer_id,
                    allocated_quantity_kg=s.allocated_quantity_kg,
                    gross_share_amount=round(s.gross_share_amount, 2),
                    deducted_expenses_amount=round(s.deducted_expenses_amount, 2),
                    net_payable_amount=net_payable,
                    paid_to_farmer_amount=0.0,
                    pending_farmer_amount=net_payable,
                    settlement_status="pending",
                    notes=s.notes,
                )
            )

    record_audit_log(
        db,
        entity_type="payment",
        entity_id=payment.id,
        action="farmer_settlements_allocated",
        actor=current_user,
        details={"count": len(payload.settlements), "total_net": round(total_net, 2)},
    )
    db.commit()
    return _build_settlement_statement(db, payment)


@router.post("/payments/{payment_id}/transactions", status_code=status.HTTP_201_CREATED)
def record_payment_transaction(
    payment_id: int,
    payload: PaymentTransactionCreate,
    current_user: User = Depends(require_roles("fpo_staff", "admin", "buyer")),
    db: Session = Depends(get_db),
):
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment record not found")
    if current_user.role == "buyer":
        own_buyer = db.query(Buyer).filter(Buyer.user_id == current_user.id).first()
        if not own_buyer or payment.buyer_id != own_buyer.id:
            raise HTTPException(status_code=403, detail="Not authorized to record payment on another buyer's order")

    if payload.direction == "buyer_to_fpo":
        existing_in = round(
            sum(
                t.amount
                for t in db.query(PaymentTransaction)
                .filter(PaymentTransaction.payment_id == payment.id, PaymentTransaction.direction == "buyer_to_fpo")
                .all()
            ),
            2,
        )
        if existing_in + payload.amount > payment.total_amount + 0.01:
            raise HTTPException(
                status_code=400,
                detail=f"Overpayment prevented: cumulative buyer payment (₹{existing_in + payload.amount}) exceeds order total (₹{payment.total_amount}).",
            )
        payment.paid_amount = round(existing_in + payload.amount, 2)
        payment.pending_amount = round(max(0.0, payment.total_amount - payment.paid_amount), 2)
        payment.payment_status = "paid" if payment.pending_amount == 0 else "partial"
        payment.payment_mode = payload.payment_mode
        if payload.transaction_reference:
            payment.transaction_reference = payload.transaction_reference
        payment.payment_date = payload.payment_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    else:
        if current_user.role == "buyer":
            raise HTTPException(status_code=403, detail="Buyers cannot record FPO-to-farmer payouts")
        if not payload.farmer_id:
            raise HTTPException(status_code=400, detail="farmer_id is required for fpo_to_farmer settlement payouts")
        fs = (
            db.query(FarmerSettlement)
            .filter(FarmerSettlement.payment_id == payment.id, FarmerSettlement.farmer_id == payload.farmer_id)
            .first()
        )
        if not fs:
            raise HTTPException(
                status_code=404,
                detail="No farmer settlement allocation found for this farmer on this payment.",
            )
        if fs.paid_to_farmer_amount + payload.amount > fs.net_payable_amount + 0.01:
            raise HTTPException(
                status_code=400,
                detail=f"Over-settlement prevented: cumulative payout exceeds farmer net payable (₹{fs.net_payable_amount}).",
            )
        fs.paid_to_farmer_amount = round(fs.paid_to_farmer_amount + payload.amount, 2)
        fs.pending_farmer_amount = round(max(0.0, fs.net_payable_amount - fs.paid_to_farmer_amount), 2)
        fs.settlement_status = "paid" if fs.pending_farmer_amount == 0 else "partial"

    tx = PaymentTransaction(
        tx_code=f"TXN-{datetime.now(timezone.utc).year}-{secrets.randbelow(90000) + 10000}",
        payment_id=payment.id,
        order_id=payment.order_id,
        direction=payload.direction,
        farmer_id=payload.farmer_id,
        buyer_id=payment.buyer_id,
        payment_stage=payload.payment_stage,
        amount=round(payload.amount, 2),
        payment_mode=payload.payment_mode,
        transaction_reference=payload.transaction_reference,
        payment_date=payload.payment_date or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        recorded_by_user_id=current_user.id,
        recorded_by_name=current_user.full_name,
        notes=payload.notes,
        is_demo=False,
    )
    db.add(tx)
    record_audit_log(
        db,
        entity_type="payment_transaction",
        entity_id=payment.id,
        action=f"{payload.direction}_{payload.payment_stage}",
        actor=current_user,
        details={"amount": payload.amount, "reference": payload.transaction_reference},
    )
    db.commit()
    return _build_settlement_statement(db, payment)


@router.post("/payments/{payment_id}/reminders", status_code=status.HTTP_201_CREATED)
def create_payment_reminder(
    payment_id: int,
    payload: PaymentReminderCreate,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment record not found")
    if current_user.role == "buyer":
        own_buyer = db.query(Buyer).filter(Buyer.user_id == current_user.id).first()
        if not own_buyer or payment.buyer_id != own_buyer.id:
            raise HTTPException(status_code=403, detail="Not authorized to record payment on another buyer's order")

    rem = PaymentReminder(
        payment_id=payment.id,
        order_id=payment.order_id,
        target_role=payload.target_role,
        target_id=payload.target_id,
        amount_due=round(payload.amount_due, 2),
        due_date=payload.due_date,
        message=payload.message,
        reminder_status="sent",
        created_by_name=current_user.full_name,
    )
    db.add(rem)
    record_audit_log(
        db,
        entity_type="payment_reminder",
        entity_id=payment.id,
        action="reminder_sent",
        actor=current_user,
        details={"target_role": payload.target_role, "amount_due": payload.amount_due},
    )
    db.commit()
    return _build_settlement_statement(db, payment)
