"""P0-B FPO Aggregation Quality Verification, Reconciliation & Farmer-Wise Order Allocation."""
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_roles
from app.database.session import get_db
from app.models.entities import (
    AggregationGroup,
    AggregationItem,
    Farmer,
    FarmerAllocation,
    Order,
    User,
)
from app.schemas.domain import AggregationQualityVerify, OrderAllocationRequest
from app.services.audit_service import record_audit_log


router = APIRouter(prefix="/api", tags=["aggregation-allocation"])


def _reconciliation_payload(db: Session, group: AggregationGroup) -> Dict[str, Any]:
    items = (
        db.query(AggregationItem)
        .filter(AggregationItem.aggregation_group_id == group.id)
        .order_by(AggregationItem.id.asc())
        .all()
    )
    allocations = (
        db.query(FarmerAllocation)
        .filter(FarmerAllocation.aggregation_group_id == group.id)
        .order_by(FarmerAllocation.id.desc())
        .all()
    )

    farmer_rows = []
    total_expected = 0.0
    total_committed = 0.0
    total_verified = 0.0
    total_allocated = 0.0
    total_remaining = 0.0

    for it in items:
        farmer = db.query(Farmer).filter(Farmer.id == it.farmer_id).first()
        actual = it.verified_quantity_kg if it.verified_quantity_kg is not None else it.committed_quantity_kg
        usable = actual if it.verification_status != "rejected" else 0.0
        rem = round(max(0.0, usable - float(it.allocated_quantity_kg or 0.0)), 2)
        variance = round(usable - float(it.expected_quantity_kg or 0.0), 2)

        total_expected += float(it.expected_quantity_kg or 0.0)
        total_committed += float(it.committed_quantity_kg or 0.0)
        total_verified += float(it.verified_quantity_kg or 0.0) if it.verified_quantity_kg is not None else 0.0
        total_allocated += float(it.allocated_quantity_kg or 0.0)
        total_remaining += rem

        farmer_rows.append(
            {
                "aggregation_item_id": it.id,
                "farmer_id": it.farmer_id,
                "farmer_name": farmer.full_name if farmer else "Unknown",
                "expected_quantity_kg": it.expected_quantity_kg,
                "committed_quantity_kg": it.committed_quantity_kg,
                "verified_quantity_kg": it.verified_quantity_kg,
                "grade": it.grade,
                "moisture_pct": it.moisture_pct,
                "verification_status": it.verification_status,
                "allocated_quantity_kg": it.allocated_quantity_kg,
                "remaining_quantity_kg": rem,
                "expected_vs_actual_variance_kg": variance,
                "inspector_notes": it.inspector_notes,
            }
        )

    alloc_rows = []
    for a in allocations:
        farmer = db.query(Farmer).filter(Farmer.id == a.farmer_id).first()
        order = db.query(Order).filter(Order.id == a.order_id).first()
        alloc_rows.append(
            {
                "id": a.id,
                "order_id": a.order_id,
                "order_code": order.order_code if order else None,
                "aggregation_item_id": a.aggregation_item_id,
                "farmer_id": a.farmer_id,
                "farmer_name": farmer.full_name if farmer else "Unknown",
                "allocated_quantity_kg": a.allocated_quantity_kg,
                "agreed_price_per_kg": a.agreed_price_per_kg,
                "gross_amount": a.gross_amount,
                "allocation_status": a.allocation_status,
                "notes": a.notes,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
        )

    return {
        "group_id": group.id,
        "group_code": group.group_code,
        "crop_name": group.crop_name,
        "variety": group.variety,
        "target_quantity_kg": group.target_quantity_kg,
        "total_expected_kg": round(total_expected, 2),
        "total_committed_kg": round(total_committed, 2),
        "total_verified_kg": round(total_verified, 2),
        "total_allocated_kg": round(total_allocated, 2),
        "remaining_unallocated_kg": round(total_remaining, 2),
        "expected_vs_actual_variance_kg": round((total_verified if total_verified > 0 else total_committed) - total_expected, 2),
        "farmer_lots": farmer_rows,
        "allocations": alloc_rows,
    }


@router.get("/aggregation/{group_id}/reconciliation")
def get_aggregation_reconciliation(
    group_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    group = db.query(AggregationGroup).filter(AggregationGroup.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Aggregation group not found")
    return _reconciliation_payload(db, group)


@router.put("/aggregation-items/{item_id}/verify")
def verify_aggregation_item_quality(
    item_id: int,
    payload: AggregationQualityVerify,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    item = db.query(AggregationItem).filter(AggregationItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Aggregation item not found")
    if payload.verified_quantity_kg < item.allocated_quantity_kg:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Verified quantity ({payload.verified_quantity_kg} kg) cannot be less than already allocated ({item.allocated_quantity_kg} kg).",
        )

    item.verified_quantity_kg = round(payload.verified_quantity_kg, 2)
    item.grade = payload.grade
    item.moisture_pct = payload.moisture_pct
    item.verification_status = payload.verification_status
    item.inspector_notes = payload.inspector_notes

    group = db.query(AggregationGroup).filter(AggregationGroup.id == item.aggregation_group_id).first()
    if group:
        siblings = db.query(AggregationItem).filter(AggregationItem.aggregation_group_id == group.id).all()
        group.collected_quantity_kg = round(
            sum(
                (s.verified_quantity_kg if s.verified_quantity_kg is not None else s.committed_quantity_kg)
                for s in siblings
                if s.verification_status != "rejected"
            ),
            2,
        )

    record_audit_log(
        db,
        entity_type="aggregation_item",
        entity_id=item.id,
        action="quality_verified",
        actor=current_user,
        details={
            "verified_quantity_kg": item.verified_quantity_kg,
            "grade": item.grade,
            "moisture_pct": item.moisture_pct,
            "verification_status": item.verification_status,
        },
    )
    db.commit()
    return _reconciliation_payload(db, group) if group else {"id": item.id, "verification_status": item.verification_status}


@router.post("/aggregation/{group_id}/allocate", status_code=status.HTTP_201_CREATED)
def allocate_aggregation_to_order(
    group_id: int,
    payload: OrderAllocationRequest,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    group = db.query(AggregationGroup).filter(AggregationGroup.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Aggregation group not found")
    order = db.query(Order).filter(Order.id == payload.order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    existing_order_alloc = sum(
        a.allocated_quantity_kg
        for a in db.query(FarmerAllocation).filter(FarmerAllocation.order_id == order.id).all()
    )
    new_alloc_total = sum(line.allocated_quantity_kg for line in payload.allocations)
    if existing_order_alloc + new_alloc_total > float(order.quantity_kg) + 0.01:
        raise HTTPException(
            status_code=400,
            detail=f"Allocation ({existing_order_alloc + new_alloc_total} kg) exceeds order quantity ({order.quantity_kg} kg).",
        )

    for line in payload.allocations:
        item = (
            db.query(AggregationItem)
            .filter(
                AggregationItem.id == line.aggregation_item_id,
                AggregationItem.aggregation_group_id == group.id,
            )
            .first()
        )
        if not item:
            raise HTTPException(status_code=404, detail=f"Aggregation item {line.aggregation_item_id} not in group")
        if item.verification_status == "rejected":
            raise HTTPException(status_code=400, detail=f"Cannot allocate rejected item {item.id}.")

        usable = item.verified_quantity_kg if item.verified_quantity_kg is not None else item.committed_quantity_kg
        available = round(max(0.0, usable - float(item.allocated_quantity_kg or 0.0)), 2)
        if line.allocated_quantity_kg > available + 0.01:
            raise HTTPException(
                status_code=400,
                detail=f"Over-allocation prevented on item {item.id}: {line.allocated_quantity_kg} kg > {available} kg remaining.",
            )

        item.allocated_quantity_kg = round(float(item.allocated_quantity_kg or 0.0) + line.allocated_quantity_kg, 2)
        gross = round(line.allocated_quantity_kg * float(order.agreed_price_per_kg), 2)
        db.add(
            FarmerAllocation(
                order_id=order.id,
                aggregation_group_id=group.id,
                aggregation_item_id=item.id,
                farmer_id=item.farmer_id,
                allocated_quantity_kg=round(line.allocated_quantity_kg, 2),
                agreed_price_per_kg=order.agreed_price_per_kg,
                gross_amount=gross,
                allocation_status="allocated",
                notes=line.notes,
            )
        )

    if not order.aggregation_group_id:
        order.aggregation_group_id = group.id

    record_audit_log(
        db,
        entity_type="aggregation_group",
        entity_id=group.id,
        action="allocated_to_order",
        actor=current_user,
        details={"order_id": order.id, "order_code": order.order_code, "allocated_kg": new_alloc_total},
    )
    db.commit()
    return _reconciliation_payload(db, group)
