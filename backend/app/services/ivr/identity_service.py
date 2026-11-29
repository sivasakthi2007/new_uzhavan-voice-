"""Phone-number normalization, registered caller lookup, and IVR PIN verification."""
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password, verify_password
from app.models.entities import Buyer, Expert, Farmer, FpoOfficer, User


def normalize_phone(raw_phone: Optional[str]) -> str:
    """
    Normalize Indian mobile/telephone numbers into canonical E.164 format (+91XXXXXXXXXX)
    while gracefully handling +91, 91, leading 0, spaces, hyphens, or landline codes.
    """
    if not raw_phone:
        return ""
    cleaned = re.sub(r"[^\d+]", "", str(raw_phone).strip())
    digits = re.sub(r"\D", "", cleaned)
    if not digits:
        return ""
    if len(digits) == 10:
        return f"+91{digits}"
    if len(digits) == 11 and digits.startswith("0"):
        return f"+91{digits[1:]}"
    if len(digits) == 12 and digits.startswith("91"):
        return f"+{digits}"
    if cleaned.startswith("+"):
        return f"+{digits}"
    return digits


def phone_last10(raw_phone: Optional[str]) -> str:
    digits = re.sub(r"\D", "", str(raw_phone or ""))
    return digits[-10:] if len(digits) >= 10 else digits


def mask_phone(raw_phone: Optional[str]) -> str:
    norm = normalize_phone(raw_phone)
    if not norm:
        return ""
    digits = re.sub(r"\D", "", norm)
    if len(digits) >= 10:
        tail = digits[-10:]
        prefix = "+91 " if norm.startswith("+91") else ""
        return f"{prefix}{tail[:2]}*** ***{tail[-2:]}"
    if len(digits) <= 4:
        return "*" * len(digits)
    return f"{digits[:2]}{'*' * (len(digits) - 4)}{digits[-2:]}"


def _match_by_phone(records: list, target_norm: str, target_10: str, attr: str = "phone"):
    for rec in records:
        val = getattr(rec, attr, None)
        if not val:
            continue
        if normalize_phone(val) == target_norm:
            return rec
        if target_10 and phone_last10(val) == target_10:
            return rec
    return None


def lookup_caller(db: Session, raw_phone: str) -> Dict[str, Any]:
    """
    Resolve caller identity across Users, Farmers, Buyers, FPO Officers, and Experts.
    Works across +91 / leading-0 / 10-digit formats without creating duplicate accounts.
    """
    norm = normalize_phone(raw_phone)
    last10 = phone_last10(raw_phone)
    if not norm:
        return {
            "recognized": False,
            "phone_normalized": "",
            "masked_phone": "",
            "caller_role": "unknown",
            "user": None,
            "farmer": None,
            "buyer": None,
            "fpo_officer": None,
            "expert": None,
            "assigned_fpo_officer": None,
            "has_ivr_pin": False,
            "display_name": "Unknown Caller",
            "tamil_name": "அடையாளம் தெரியாத அழைப்பாளர்",
            "district": None,
            "preferred_language": "ta",
        }

    users = db.query(User).filter(User.is_active == True).all()  # noqa: E712
    user = _match_by_phone(users, norm, last10)

    farmers = db.query(Farmer).filter(Farmer.is_active == True).all()  # noqa: E712
    farmer = (
        db.query(Farmer).filter(Farmer.user_id == user.id).first()
        if user and user.role == "farmer"
        else None
    ) or _match_by_phone(farmers, norm, last10)

    buyers = db.query(Buyer).all()
    buyer = (
        db.query(Buyer).filter(Buyer.user_id == user.id).first()
        if user and user.role == "buyer"
        else None
    ) or _match_by_phone(buyers, norm, last10)

    officers = db.query(FpoOfficer).filter(FpoOfficer.is_active == True).all()  # noqa: E712
    fpo_officer = _match_by_phone(officers, norm, last10)

    experts = db.query(Expert).all()
    expert = _match_by_phone(experts, norm, last10)

    if not user and farmer and farmer.user_id:
        user = db.query(User).filter(User.id == farmer.user_id).first()
    if not user and buyer and buyer.user_id:
        user = db.query(User).filter(User.id == buyer.user_id).first()

    # Determine role
    if farmer:
        caller_role = "farmer"
    elif buyer:
        caller_role = "buyer"
    elif fpo_officer or (user and user.role == "fpo_staff"):
        caller_role = "fpo_staff"
    elif expert or (user and user.role == "expert"):
        caller_role = "expert"
    elif user:
        caller_role = user.role
    else:
        caller_role = "unknown"

    # Determine assigned/regional FPO officer for routing
    assigned_officer = None
    if farmer and farmer.assigned_fpo_officer_id:
        assigned_officer = (
            db.query(FpoOfficer)
            .filter(FpoOfficer.id == farmer.assigned_fpo_officer_id, FpoOfficer.is_active == True)  # noqa: E712
            .first()
        )
    if not assigned_officer and farmer:
        assigned_officer = (
            db.query(FpoOfficer)
            .filter(
                FpoOfficer.district == farmer.district,
                FpoOfficer.verification_status == "verified",
                FpoOfficer.is_active == True,  # noqa: E712
            )
            .first()
        )
    if not assigned_officer:
        assigned_officer = (
            db.query(FpoOfficer)
            .filter(FpoOfficer.verification_status == "verified", FpoOfficer.is_active == True)  # noqa: E712
            .first()
        )

    display_name = (
        (farmer.full_name if farmer else None)
        or (buyer.organization_name if buyer else None)
        or (fpo_officer.officer_name if fpo_officer else None)
        or (expert.full_name if expert else None)
        or (user.full_name if user else None)
        or "Unregistered Caller"
    )
    tamil_name = (
        (farmer.tamil_name if farmer else None)
        or (expert.tamil_name if expert else None)
        or display_name
    )
    district = (
        (farmer.district if farmer else None)
        or (buyer.district if buyer else None)
        or (fpo_officer.district if fpo_officer else None)
        or (assigned_officer.district if assigned_officer else None)
    )
    preferred_language = (
        (farmer.preferred_language if farmer else None)
        or (user.preferred_language if user else None)
        or "ta"
    )

    return {
        "recognized": caller_role != "unknown",
        "phone_normalized": norm,
        "masked_phone": mask_phone(norm),
        "caller_role": caller_role,
        "user": user,
        "farmer": farmer,
        "buyer": buyer,
        "fpo_officer": fpo_officer,
        "expert": expert,
        "assigned_fpo_officer": assigned_officer,
        "has_ivr_pin": bool(user and user.ivr_pin_hash),
        "display_name": display_name,
        "tamil_name": tamil_name,
        "district": district,
        "preferred_language": preferred_language,
    }


def set_user_ivr_pin(db: Session, user: User, pin: str) -> None:
    user.ivr_pin_hash = hash_password(pin)
    user.ivr_pin_attempts = 0
    user.ivr_pin_locked_until = None
    db.flush()


def verify_user_ivr_pin(db: Session, user: Optional[User], pin: str) -> Tuple[bool, str]:
    """
    Verify user's 4-6 digit IVR PIN with brute-force lockout protection.
    Never used to collect bank/UPI credentials.
    """
    if not user:
        return False, "user_not_found"
    now = datetime.now(timezone.utc)
    locked_until = user.ivr_pin_locked_until
    if locked_until:
        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        if locked_until > now:
            return False, "locked"

    if not user.ivr_pin_hash:
        return False, "pin_not_set"

    if verify_password(pin, user.ivr_pin_hash):
        user.ivr_pin_attempts = 0
        user.ivr_pin_locked_until = None
        db.commit()
        return True, "verified"

    settings = get_settings()
    user.ivr_pin_attempts = (user.ivr_pin_attempts or 0) + 1
    if user.ivr_pin_attempts >= settings.IVR_PIN_MAX_ATTEMPTS:
        user.ivr_pin_locked_until = now + timedelta(minutes=15)
        db.commit()
        return False, "locked"

    db.commit()
    return False, "invalid_pin"
