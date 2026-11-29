"""P0-F Buyer-Side Portal API: Buyer profile/verification, crop demand creation & scoped portal views."""
import secrets
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token, get_optional_user, hash_password, require_roles
from app.database.session import get_db
from app.models.entities import Buyer, BuyerRequirement, User
from app.schemas.domain import BuyerPortalRequirementCreate, BuyerRegisterRequest, BuyerVerifyRequest
from app.services.audit_service import record_audit_log


router = APIRouter(prefix="/api", tags=["buyer-portal"])


def _get_own_buyer(db: Session, current_user: User) -> Buyer:
    buyer = db.query(Buyer).filter(Buyer.user_id == current_user.id).first()
    if not buyer:
        raise HTTPException(status_code=404, detail="Buyer profile not found for current account")
    return buyer


@router.post("/buyers/register", status_code=status.HTTP_201_CREATED)
def register_buyer_portal_account(
    payload: BuyerRegisterRequest,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if current_user is None and not settings.DEMO_AUTH_ENABLED:
        raise HTTPException(status_code=401, detail="Authentication required")
    if db.query(User).filter(User.phone == payload.phone).first():
        raise HTTPException(status_code=409, detail="Phone number already registered")

    raw_pwd = payload.password or secrets.token_urlsafe(12)
    username = f"buyer_{payload.phone}"
    user = User(
        username=username,
        email=payload.email,
        phone=payload.phone,
        password_hash=hash_password(raw_pwd),
        role="buyer",
        full_name=f"{payload.contact_person} ({payload.organization_name})",
        preferred_language="en",
        is_demo=False,
    )
    db.add(user)
    db.flush()

    buyer = Buyer(
        user_id=user.id,
        organization_name=payload.organization_name,
        contact_person=payload.contact_person,
        phone=payload.phone,
        email=payload.email,
        buyer_type=payload.buyer_type,
        location=payload.location,
        district=payload.district,
        verified_status="pending",
        is_demo=False,
    )
    db.add(buyer)
    db.flush()
    record_audit_log(db, "buyer", buyer.id, "registered", current_user or user, {"org": buyer.organization_name})
    db.commit()
    db.refresh(buyer)

    token = create_access_token(user_id=user.id, role="buyer", is_demo_session=(current_user is None))
    return {
        "buyer": {
            "id": buyer.id,
            "user_id": buyer.user_id,
            "organization_name": buyer.organization_name,
            "contact_person": buyer.contact_person,
            "phone": buyer.phone,
            "email": buyer.email,
            "buyer_type": buyer.buyer_type,
            "location": buyer.location,
            "district": buyer.district,
            "verified_status": buyer.verified_status,
        },
        "access_token": token if current_user is None else None,
        "username": username,
    }


@router.get("/buyer/profile")
def get_buyer_profile(
    current_user: User = Depends(require_roles("buyer")),
    db: Session = Depends(get_db),
):
    b = _get_own_buyer(db, current_user)
    return {
        "id": b.id,
        "user_id": b.user_id,
        "organization_name": b.organization_name,
        "contact_person": b.contact_person,
        "phone": b.phone,
        "email": b.email,
        "buyer_type": b.buyer_type,
        "location": b.location,
        "district": b.district,
        "verified_status": b.verified_status,
        "is_demo": b.is_demo,
    }


@router.put("/buyers/{buyer_id}/verify")
def verify_buyer_organization(
    buyer_id: int,
    payload: BuyerVerifyRequest,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    b = db.query(Buyer).filter(Buyer.id == buyer_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Buyer not found")
    b.verified_status = payload.verified_status
    record_audit_log(db, "buyer", b.id, "verification_updated", current_user, {"status": payload.verified_status})
    db.commit()
    db.refresh(b)
    return {"id": b.id, "organization_name": b.organization_name, "verified_status": b.verified_status}


@router.get("/buyer/requirements")
def list_my_buyer_requirements(
    current_user: User = Depends(require_roles("buyer")),
    db: Session = Depends(get_db),
):
    b = _get_own_buyer(db, current_user)
    reqs = (
        db.query(BuyerRequirement)
        .filter(BuyerRequirement.buyer_id == b.id)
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
        }
        for r in reqs
    ]


@router.post("/buyer/requirements", status_code=status.HTTP_201_CREATED)
def create_my_buyer_requirement(
    payload: BuyerPortalRequirementCreate,
    current_user: User = Depends(require_roles("buyer")),
    db: Session = Depends(get_db),
):
    b = _get_own_buyer(db, current_user)
    req = BuyerRequirement(
        buyer_id=b.id,
        crop_name=payload.crop_name,
        variety=payload.variety,
        quantity_kg=payload.quantity_kg,
        delivery_location=payload.delivery_location,
        buyer_offer_price_per_kg=payload.buyer_offer_price_per_kg,
        reference_market_price_per_kg=payload.reference_market_price_per_kg,
        expected_delivery_date=payload.expected_delivery_date,
        quality_specs=payload.quality_specs,
        connection_status="open",
        is_demo=False,
    )
    db.add(req)
    db.flush()
    record_audit_log(
        db,
        "buyer_requirement",
        req.id,
        "created_by_buyer",
        current_user,
        {"crop_name": req.crop_name, "quantity_kg": req.quantity_kg},
    )
    db.commit()
    db.refresh(req)
    return {"id": req.id, "connection_status": req.connection_status, "crop_name": req.crop_name}
