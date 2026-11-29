"""Verified FPO Officer & Local Support Network discovery endpoints (Swipe-to-Call backend)."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, get_farmer_for_user, require_roles, verify_farmer_access
from app.database.session import get_db
from app.models.entities import Farmer, FpoOfficer, LocalSupportContact, User
from app.schemas.domain import (
    CallIntentLogRequest,
    FpoOfficerOut,
    LocalSupportContactCreate,
    LocalSupportContactOut,
    LocalSupportContactVerifyRequest,
    SupportContactsBundleOut,
)
from app.services.audit_service import record_audit_log


router = APIRouter(prefix="/api", tags=["support-contacts"])


def _resolve_fpo_officer(db: Session, farmer: Optional[Farmer], district_override: Optional[str]) -> Optional[FpoOfficer]:
    if farmer and farmer.assigned_fpo_officer_id:
        assigned = (
            db.query(FpoOfficer)
            .filter(
                FpoOfficer.id == farmer.assigned_fpo_officer_id,
                FpoOfficer.verification_status == "verified",
                FpoOfficer.is_active == True,  # noqa: E712
            )
            .first()
        )
        if assigned:
            return assigned

    if farmer and farmer.fpo_member_code:
        prefix = "-".join(farmer.fpo_member_code.split("-")[:2])
        if prefix:
            by_code = (
                db.query(FpoOfficer)
                .filter(
                    FpoOfficer.fpo_code == prefix,
                    FpoOfficer.verification_status == "verified",
                    FpoOfficer.is_active == True,  # noqa: E712
                )
                .first()
            )
            if by_code:
                return by_code

    target_district = (district_override or (farmer.district if farmer else "") or "").strip()
    if target_district:
        by_dist = (
            db.query(FpoOfficer)
            .filter(
                FpoOfficer.district.ilike(f"%{target_district}%"),
                FpoOfficer.verification_status == "verified",
                FpoOfficer.is_active == True,  # noqa: E712
            )
            .first()
        )
        if by_dist:
            return by_dist

    return None


@router.get("/support-contacts", response_model=SupportContactsBundleOut)
def get_verified_support_contacts(
    farmer_id: Optional[int] = Query(default=None),
    district: Optional[str] = Query(default=None, max_length=150),
    village: Optional[str] = Query(default=None, max_length=150),
    service_type: Optional[str] = Query(default=None),
    current_user: User = Depends(require_roles("farmer", "fpo_staff", "expert", "admin")),
    db: Session = Depends(get_db),
):
    """
    Return the farmer's assigned verified FPO officer and nearby verified local support contacts.
    Uses saved farmer district/village unless manual override is provided; never invents contacts.
    """
    farmer: Optional[Farmer] = None
    if current_user.role == "farmer":
        farmer = get_farmer_for_user(db, current_user)
        if not farmer:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farmer profile not found")
        if farmer_id is not None and farmer_id != farmer.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied for requested farmer")
    elif farmer_id is not None:
        farmer = db.query(Farmer).filter(Farmer.id == farmer_id).first()
        if not farmer:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farmer not found")

    effective_district = (district if district is not None else (farmer.district if farmer else "")).strip()
    effective_village = (village if village is not None else (farmer.village if farmer else "")).strip()

    fpo_officer = _resolve_fpo_officer(db, farmer, effective_district or None)

    query = db.query(LocalSupportContact).filter(
        LocalSupportContact.verification_status == "verified",
        LocalSupportContact.is_active == True,  # noqa: E712
    )
    if service_type and service_type != "all":
        query = query.filter(LocalSupportContact.service_type == service_type)

    if effective_district:
        query = query.filter(LocalSupportContact.district.ilike(f"%{effective_district}%"))
    elif effective_village:
        query = query.filter(LocalSupportContact.village.ilike(f"%{effective_village}%"))

    contacts = query.order_by(LocalSupportContact.service_type.asc(), LocalSupportContact.name.asc()).all()

    return SupportContactsBundleOut(
        farmer_location={
            "district": effective_district,
            "village": effective_village,
            "source": "manual_override" if (district or village) else "saved_profile",
        },
        fpo_officer=FpoOfficerOut.model_validate(fpo_officer) if fpo_officer else None,
        local_contacts=[LocalSupportContactOut.model_validate(c) for c in contacts],
    )


@router.post("/local-support-contacts", response_model=LocalSupportContactOut, status_code=status.HTTP_201_CREATED)
def create_local_support_contact(
    payload: LocalSupportContactCreate,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    """Register a local service provider contact (FPO staff/admin only)."""
    contact = LocalSupportContact(
        service_type=payload.service_type,
        service_label_ta=payload.service_label_ta,
        service_label_en=payload.service_label_en,
        name=payload.name,
        organization=payload.organization,
        phone=payload.phone.strip(),
        village=payload.village.strip(),
        taluk=payload.taluk,
        district=payload.district.strip(),
        verification_status=payload.verification_status,
        availability_status=payload.availability_status,
        notes=payload.notes,
        is_active=True,
        is_demo=False,
    )
    db.add(contact)
    db.flush()
    record_audit_log(
        db,
        entity_type="local_support_contact",
        entity_id=contact.id,
        action="created",
        actor=current_user,
        details={"service_type": contact.service_type, "verification_status": contact.verification_status},
    )
    db.commit()
    db.refresh(contact)
    return LocalSupportContactOut.model_validate(contact)


@router.put("/local-support-contacts/{contact_id}/verify", response_model=LocalSupportContactOut)
def verify_local_support_contact(
    contact_id: int,
    payload: LocalSupportContactVerifyRequest,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    """Verify or suspend a local support network contact (FPO staff/admin only)."""
    contact = db.query(LocalSupportContact).filter(LocalSupportContact.id == contact_id).first()
    if not contact:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Local support contact not found")
    contact.verification_status = payload.verification_status
    record_audit_log(
        db,
        entity_type="local_support_contact",
        entity_id=contact.id,
        action="verification_updated",
        actor=current_user,
        details={"verification_status": payload.verification_status},
    )
    db.commit()
    db.refresh(contact)
    return LocalSupportContactOut.model_validate(contact)


@router.post("/support-contacts/call-intent")
def record_call_dialer_intent(
    payload: CallIntentLogRequest,
    current_user: User = Depends(require_roles("farmer", "fpo_staff", "expert", "admin")),
    db: Session = Depends(get_db),
):
    """Log audit record that the device dialer was opened after confirmation (does not claim answered call)."""
    if current_user.role == "farmer" and payload.farmer_id:
        verify_farmer_access(db, current_user, payload.farmer_id)

    record_audit_log(
        db,
        entity_type=payload.contact_category,
        entity_id=payload.contact_id,
        action="tel_dialer_opened",
        actor=current_user,
        details={"note": "User confirmed swipe-to-call dialer handoff"},
    )
    db.commit()
    return {"status": "dialer_handoff_logged", "contact_category": payload.contact_category, "contact_id": payload.contact_id}
