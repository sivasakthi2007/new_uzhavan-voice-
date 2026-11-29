"""P0-E Transporter Operations API: registration, verification, vehicles, assignment & dispatch/delivery."""
import secrets
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    get_current_user,
    get_optional_user,
    hash_password,
    require_roles,
)
from app.database.session import get_db
from app.models.entities import (
    LogisticsUpdate,
    Order,
    OrderCostBreakdown,
    TransportJob,
    Transporter,
    User,
    Vehicle,
)
from app.schemas.domain import (
    TransportJobAssignRequest,
    TransportJobCreate,
    TransportJobStatusUpdate,
    TransporterCreate,
    TransporterVerifyRequest,
    VehicleCreate,
)
from app.services.audit_service import record_audit_log


router = APIRouter(prefix="/api", tags=["transporter-operations"])


def _serialize_transporter(db: Session, tr: Transporter) -> Dict[str, Any]:
    vehicles = db.query(Vehicle).filter(Vehicle.transporter_id == tr.id).order_by(Vehicle.id.asc()).all()
    return {
        "id": tr.id,
        "user_id": tr.user_id,
        "transporter_code": tr.transporter_code,
        "full_name": tr.full_name,
        "organization_name": tr.organization_name,
        "phone": tr.phone,
        "district": tr.district,
        "license_number": tr.license_number,
        "verification_status": tr.verification_status,
        "is_active": tr.is_active,
        "is_demo": tr.is_demo,
        "vehicles": [
            {
                "id": v.id,
                "transporter_id": v.transporter_id,
                "vehicle_number": v.vehicle_number,
                "vehicle_type": v.vehicle_type,
                "capacity_kg": v.capacity_kg,
                "availability_status": v.availability_status,
                "notes": v.notes,
            }
            for v in vehicles
        ],
    }


def _serialize_job(db: Session, job: TransportJob) -> Dict[str, Any]:
    order = db.query(Order).filter(Order.id == job.order_id).first()
    tr = db.query(Transporter).filter(Transporter.id == job.transporter_id).first() if job.transporter_id else None
    vh = db.query(Vehicle).filter(Vehicle.id == job.vehicle_id).first() if job.vehicle_id else None
    return {
        "id": job.id,
        "job_code": job.job_code,
        "order_id": job.order_id,
        "order_code": order.order_code if order else None,
        "crop_name": order.crop_name if order else None,
        "transporter_id": job.transporter_id,
        "transporter_name": tr.full_name if tr else None,
        "transporter_org": tr.organization_name if tr else None,
        "vehicle_id": job.vehicle_id,
        "vehicle_number": vh.vehicle_number if vh else None,
        "vehicle_type": vh.vehicle_type if vh else None,
        "vehicle_capacity_kg": vh.capacity_kg if vh else None,
        "pickup_location": job.pickup_location,
        "drop_location": job.drop_location,
        "scheduled_pickup_at": job.scheduled_pickup_at,
        "cargo_weight_kg": job.cargo_weight_kg,
        "estimated_transport_cost": job.estimated_transport_cost,
        "actual_transport_cost": job.actual_transport_cost,
        "job_status": job.job_status,
        "loading_confirmed_at": job.loading_confirmed_at,
        "dispatched_at": job.dispatched_at,
        "delivered_at": job.delivered_at,
        "driver_notes": job.driver_notes,
        "is_demo": job.is_demo,
    }


@router.get("/transporters")
def list_transporters(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Transporter)
    if current_user.role == "transporter":
        q = q.filter(Transporter.user_id == current_user.id)
    elif current_user.role not in {"fpo_staff", "admin"}:
        raise HTTPException(status_code=403, detail="Not authorized to list transporters")
    return [_serialize_transporter(db, tr) for tr in q.order_by(Transporter.id.desc()).all()]


@router.post("/transporters", status_code=status.HTTP_201_CREATED)
def register_transporter(
    payload: TransporterCreate,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if current_user is None and not settings.DEMO_AUTH_ENABLED:
        raise HTTPException(status_code=401, detail="Authentication required")
    if db.query(Transporter).filter(Transporter.phone == payload.phone).first():
        raise HTTPException(status_code=409, detail="Transporter phone already registered")

    raw_pwd = payload.password or secrets.token_urlsafe(12)
    username = f"tr_{payload.phone}"
    user = User(
        username=username,
        phone=payload.phone,
        password_hash=hash_password(raw_pwd),
        role="transporter",
        full_name=payload.full_name,
        preferred_language="ta",
        is_demo=False,
    )
    db.add(user)
    db.flush()

    tr = Transporter(
        user_id=user.id,
        transporter_code=f"TRN-{payload.district[:3].upper()}-{secrets.randbelow(900) + 100}",
        full_name=payload.full_name,
        organization_name=payload.organization_name,
        phone=payload.phone,
        district=payload.district,
        license_number=payload.license_number,
        verification_status="pending",
        is_demo=False,
    )
    db.add(tr)
    db.flush()
    actor = current_user or user
    record_audit_log(db, "transporter", tr.id, "registered", actor, {"code": tr.transporter_code})
    db.commit()
    db.refresh(tr)

    token = create_access_token(user_id=user.id, role="transporter", is_demo_session=(current_user is None))
    return {
        "transporter": _serialize_transporter(db, tr),
        "access_token": token if current_user is None else None,
        "username": username,
    }


@router.put("/transporters/{transporter_id}/verify")
def verify_transporter(
    transporter_id: int,
    payload: TransporterVerifyRequest,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    tr = db.query(Transporter).filter(Transporter.id == transporter_id).first()
    if not tr:
        raise HTTPException(status_code=404, detail="Transporter not found")
    tr.verification_status = payload.verification_status
    record_audit_log(
        db, "transporter", tr.id, "verification_updated", current_user, {"status": payload.verification_status}
    )
    db.commit()
    db.refresh(tr)
    return _serialize_transporter(db, tr)


@router.get("/vehicles")
def list_vehicles(
    transporter_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Vehicle)
    if current_user.role == "transporter":
        tr = db.query(Transporter).filter(Transporter.user_id == current_user.id).first()
        if not tr:
            return []
        q = q.filter(Vehicle.transporter_id == tr.id)
    elif transporter_id:
        q = q.filter(Vehicle.transporter_id == transporter_id)
    return [
        {
            "id": v.id,
            "transporter_id": v.transporter_id,
            "vehicle_number": v.vehicle_number,
            "vehicle_type": v.vehicle_type,
            "capacity_kg": v.capacity_kg,
            "availability_status": v.availability_status,
            "notes": v.notes,
        }
        for v in q.order_by(Vehicle.id.desc()).all()
    ]


@router.post("/vehicles", status_code=status.HTTP_201_CREATED)
def add_vehicle(
    payload: VehicleCreate,
    current_user: User = Depends(require_roles("transporter", "fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    if current_user.role == "transporter":
        tr = db.query(Transporter).filter(Transporter.user_id == current_user.id).first()
        if not tr:
            raise HTTPException(status_code=404, detail="Transporter profile not found")
        tid = tr.id
    else:
        if not payload.transporter_id:
            raise HTTPException(status_code=400, detail="transporter_id is required")
        tid = payload.transporter_id
        tr = db.query(Transporter).filter(Transporter.id == tid).first()
        if not tr:
            raise HTTPException(status_code=404, detail="Transporter not found")

    if db.query(Vehicle).filter(Vehicle.vehicle_number == payload.vehicle_number).first():
        raise HTTPException(status_code=409, detail="Vehicle number already registered")

    vh = Vehicle(
        transporter_id=tid,
        vehicle_number=payload.vehicle_number,
        vehicle_type=payload.vehicle_type,
        capacity_kg=payload.capacity_kg,
        availability_status="available",
        notes=payload.notes,
        is_demo=False,
    )
    db.add(vh)
    db.flush()
    record_audit_log(db, "vehicle", vh.id, "added", current_user, {"vehicle_number": vh.vehicle_number})
    db.commit()
    db.refresh(vh)
    return {
        "id": vh.id,
        "transporter_id": vh.transporter_id,
        "vehicle_number": vh.vehicle_number,
        "vehicle_type": vh.vehicle_type,
        "capacity_kg": vh.capacity_kg,
        "availability_status": vh.availability_status,
    }


@router.get("/transport-jobs")
def list_transport_jobs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(TransportJob)
    if current_user.role == "transporter":
        tr = db.query(Transporter).filter(Transporter.user_id == current_user.id).first()
        if tr:
            q = q.filter(or_(TransportJob.transporter_id == tr.id, TransportJob.job_status == "requested"))
        else:
            q = q.filter(TransportJob.job_status == "requested")
    jobs = q.order_by(TransportJob.id.desc()).all()
    return [_serialize_job(db, j) for j in jobs]


@router.post("/transport-jobs", status_code=status.HTTP_201_CREATED)
def create_transport_request(
    payload: TransportJobCreate,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    order = db.query(Order).filter(Order.id == payload.order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    job = TransportJob(
        job_code=f"TRJ-{datetime.now(timezone.utc).year}-{secrets.randbelow(9000) + 1000}",
        order_id=order.id,
        pickup_location=payload.pickup_location,
        drop_location=payload.drop_location,
        scheduled_pickup_at=payload.scheduled_pickup_at,
        cargo_weight_kg=payload.cargo_weight_kg,
        estimated_transport_cost=payload.estimated_transport_cost,
        job_status="requested",
        driver_notes=payload.driver_notes,
        is_demo=False,
    )
    db.add(job)
    db.flush()
    record_audit_log(db, "transport_job", job.id, "requested", current_user, {"order_code": order.order_code})
    db.commit()
    db.refresh(job)
    return _serialize_job(db, job)


@router.put("/transport-jobs/{job_id}/assign")
def assign_vehicle_to_job(
    job_id: int,
    payload: TransportJobAssignRequest,
    current_user: User = Depends(require_roles("fpo_staff", "admin", "transporter")),
    db: Session = Depends(get_db),
):
    job = db.query(TransportJob).filter(TransportJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Transport job not found")
    vh = db.query(Vehicle).filter(Vehicle.id == payload.vehicle_id).first()
    if not vh:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    tr = db.query(Transporter).filter(Transporter.id == vh.transporter_id).first()
    if not tr or tr.verification_status != "verified":
        raise HTTPException(status_code=400, detail="Only verified transporters can be assigned to transport jobs.")
    if current_user.role == "transporter" and tr.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Cannot assign another transporter's vehicle.")
    if vh.capacity_kg < job.cargo_weight_kg:
        raise HTTPException(
            status_code=400,
            detail=f"Over-capacity prevented: vehicle capacity ({vh.capacity_kg} kg) < cargo ({job.cargo_weight_kg} kg).",
        )

    job.transporter_id = tr.id
    job.vehicle_id = vh.id
    job.scheduled_pickup_at = payload.scheduled_pickup_at or job.scheduled_pickup_at
    if payload.estimated_transport_cost is not None:
        job.estimated_transport_cost = payload.estimated_transport_cost
    job.job_status = "pickup_scheduled" if job.scheduled_pickup_at else "vehicle_assigned"
    vh.availability_status = "assigned"

    order = db.query(Order).filter(Order.id == job.order_id).first()
    if order:
        order.transport_status = "scheduled"
        db.add(
            LogisticsUpdate(
                order_id=order.id,
                location=job.pickup_location,
                transport_status="scheduled",
                vehicle_info=f"{vh.vehicle_number} ({vh.vehicle_type})",
                notes=f"Vehicle assigned by {current_user.full_name}.",
                updated_by=current_user.full_name,
            )
        )

    record_audit_log(
        db,
        "transport_job",
        job.id,
        "vehicle_assigned",
        current_user,
        {"vehicle_number": vh.vehicle_number, "job_status": job.job_status},
    )
    db.commit()
    db.refresh(job)
    return _serialize_job(db, job)


@router.put("/transport-jobs/{job_id}/status")
def update_transport_job_status(
    job_id: int,
    payload: TransportJobStatusUpdate,
    current_user: User = Depends(require_roles("transporter", "fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    job = db.query(TransportJob).filter(TransportJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Transport job not found")
    if current_user.role == "transporter":
        tr = db.query(Transporter).filter(Transporter.user_id == current_user.id).first()
        if not tr or job.transporter_id != tr.id:
            raise HTTPException(status_code=403, detail="Not authorized to update this transport job")

    now_iso = datetime.now(timezone.utc).isoformat()
    job.job_status = payload.job_status
    if payload.driver_notes is not None:
        job.driver_notes = payload.driver_notes
    if payload.actual_transport_cost is not None:
        job.actual_transport_cost = payload.actual_transport_cost

    if payload.job_status == "loading_confirmed":
        job.loading_confirmed_at = now_iso
    elif payload.job_status == "in_transit":
        job.dispatched_at = now_iso
    elif payload.job_status == "delivered":
        job.delivered_at = now_iso
        if job.vehicle_id:
            vh = db.query(Vehicle).filter(Vehicle.id == job.vehicle_id).first()
            if vh:
                vh.availability_status = "available"

    order = db.query(Order).filter(Order.id == job.order_id).first()
    if order:
        mapped_order_transport = (
            "delivered"
            if payload.job_status == "delivered"
            else ("in_transit" if payload.job_status in {"in_transit", "loading_confirmed"} else "scheduled")
        )
        order.transport_status = mapped_order_transport
        if payload.job_status == "in_transit":
            order.order_status = "dispatched"
        elif payload.job_status == "delivered":
            order.order_status = "delivered"

        vh = db.query(Vehicle).filter(Vehicle.id == job.vehicle_id).first() if job.vehicle_id else None
        db.add(
            LogisticsUpdate(
                order_id=order.id,
                location=payload.location or (job.drop_location if payload.job_status == "delivered" else job.pickup_location),
                transport_status=mapped_order_transport,
                vehicle_info=f"{vh.vehicle_number} ({vh.vehicle_type})" if vh else None,
                notes=payload.driver_notes or f"Transport milestone: {payload.job_status}",
                updated_by=current_user.full_name,
            )
        )

        if payload.actual_transport_cost is not None:
            bd = db.query(OrderCostBreakdown).filter(OrderCostBreakdown.order_id == order.id).first()
            if bd:
                bd.actual_transport_cost = payload.actual_transport_cost
                bd.actual_total_expenses = round(
                    bd.actual_transport_cost
                    + bd.actual_loading_cost
                    + bd.actual_commission_cost
                    + bd.actual_storage_cost
                    + bd.actual_wastage_cost
                    + bd.actual_other_expenses,
                    2,
                )
                bd.actual_net_return = round(bd.gross_selling_value - bd.actual_total_expenses, 2)

    record_audit_log(
        db,
        "transport_job",
        job.id,
        "status_updated",
        current_user,
        {"job_status": payload.job_status, "actual_transport_cost": job.actual_transport_cost},
    )
    db.commit()
    db.refresh(job)
    return _serialize_job(db, job)
