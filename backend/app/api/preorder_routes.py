"""P0-A Complete Pre-Order Lifecycle: Upcoming Harvest Listings, Offers/Counter-Offers, Partial Booking & Order Conversion."""
import secrets
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_current_user, get_farmer_for_user, require_roles, verify_farmer_access
from app.database.session import get_db
from app.models.entities import (
    Buyer,
    Crop,
    Farmer,
    HarvestListing,
    LogisticsUpdate,
    NegotiationOffer,
    Order,
    Payment,
    PreOrderBooking,
    User,
)
from app.schemas.domain import (
    BookingActionRequest,
    CounterOfferCreate,
    HarvestListingCreate,
    PreOrderBookingCreate,
)
from app.services.audit_service import record_audit_log


router = APIRouter(prefix="/api", tags=["preorders-lifecycle"])


def _sync_listing_status(db: Session, listing: HarvestListing) -> None:
    if listing.listing_status in {"closed", "cancelled"}:
        return
    if listing.remaining_quantity_kg <= 0.001:
        listing.remaining_quantity_kg = 0.0
        listing.listing_status = "fully_booked"
    elif listing.booked_quantity_kg > 0:
        listing.listing_status = "partially_booked"
    else:
        listing.listing_status = "open"


def _atomic_adjust_listing_reservation(db: Session, listing_id: int, delta_kg: float) -> HarvestListing:
    """
    Atomically reserve (+delta_kg) or release (-delta_kg) quantity on a harvest listing.
    Prevents concurrent overbooking via conditional SQL update checking remaining_quantity_kg >= delta.
    Uses PostgreSQL-compatible GREATEST/LEAST and numeric casts when connected to PostgreSQL.
    """
    dialect_name = db.bind.dialect.name if db.bind is not None else "sqlite"
    is_postgres = dialect_name == "postgresql"

    if delta_kg > 0:
        update_sql = (
            "UPDATE harvest_listings "
            "SET booked_quantity_kg = ROUND((booked_quantity_kg + :delta)::numeric, 2), "
            "    remaining_quantity_kg = ROUND((remaining_quantity_kg - :delta)::numeric, 2) "
            "WHERE id = :lid AND remaining_quantity_kg >= :delta "
            "  AND listing_status NOT IN ('closed', 'cancelled')"
            if is_postgres
            else "UPDATE harvest_listings "
            "SET booked_quantity_kg = ROUND(booked_quantity_kg + :delta, 2), "
            "    remaining_quantity_kg = ROUND(remaining_quantity_kg - :delta, 2) "
            "WHERE id = :lid AND remaining_quantity_kg >= :delta "
            "  AND listing_status NOT IN ('closed', 'cancelled')"
        )
        res = db.execute(text(update_sql), {"delta": round(delta_kg, 2), "lid": listing_id})
        if res.rowcount != 1:
            listing = db.query(HarvestListing).filter(HarvestListing.id == listing_id).first()
            rem = listing.remaining_quantity_kg if listing else 0.0
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Overbooking prevented: requested quantity exceeds remaining available quantity ({rem} kg left).",
            )
    elif delta_kg < 0:
        release = round(abs(delta_kg), 2)
        release_sql = (
            "UPDATE harvest_listings "
            "SET booked_quantity_kg = GREATEST(0, ROUND((booked_quantity_kg - :rel)::numeric, 2)), "
            "    remaining_quantity_kg = LEAST(total_available_kg, ROUND((remaining_quantity_kg + :rel)::numeric, 2)) "
            "WHERE id = :lid"
            if is_postgres
            else "UPDATE harvest_listings "
            "SET booked_quantity_kg = MAX(0, ROUND(booked_quantity_kg - :rel, 2)), "
            "    remaining_quantity_kg = MIN(total_available_kg, ROUND(remaining_quantity_kg + :rel, 2)) "
            "WHERE id = :lid"
        )
        db.execute(text(release_sql), {"rel": release, "lid": listing_id})
    db.flush()
    listing = db.query(HarvestListing).filter(HarvestListing.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Harvest listing not found")
    db.refresh(listing)
    _sync_listing_status(db, listing)
    return listing


def _serialize_listing(db: Session, l: HarvestListing) -> Dict[str, Any]:
    farmer = db.query(Farmer).filter(Farmer.id == l.farmer_id).first()
    return {
        "id": l.id,
        "listing_code": l.listing_code,
        "farmer_id": l.farmer_id,
        "farmer_name": farmer.full_name if farmer else "Unknown",
        "farmer_tamil_name": farmer.tamil_name if farmer else None,
        "farm_id": l.farm_id,
        "crop_id": l.crop_id,
        "crop_name": l.crop_name,
        "crop_name_ta": l.crop_name_ta,
        "variety": l.variety,
        "quality_grade": l.quality_grade,
        "expected_harvest_date": l.expected_harvest_date,
        "harvest_location": l.harvest_location,
        "district": l.district,
        "total_available_kg": l.total_available_kg,
        "booked_quantity_kg": l.booked_quantity_kg,
        "remaining_quantity_kg": l.remaining_quantity_kg,
        "reference_market_price_per_kg": l.reference_market_price_per_kg,
        "expected_price_per_kg": l.expected_price_per_kg,
        "listing_status": l.listing_status,
        "notes": l.notes,
        "is_demo": l.is_demo,
        "created_at": l.created_at.isoformat() if l.created_at else None,
    }


def _serialize_booking(db: Session, b: PreOrderBooking) -> Dict[str, Any]:
    listing = db.query(HarvestListing).filter(HarvestListing.id == b.harvest_listing_id).first()
    buyer = db.query(Buyer).filter(Buyer.id == b.buyer_id).first()
    farmer = db.query(Farmer).filter(Farmer.id == b.farmer_id).first()
    offers = (
        db.query(NegotiationOffer)
        .filter(NegotiationOffer.booking_id == b.id)
        .order_by(NegotiationOffer.id.asc())
        .all()
    )
    return {
        "id": b.id,
        "booking_code": b.booking_code,
        "harvest_listing_id": b.harvest_listing_id,
        "listing_code": listing.listing_code if listing else None,
        "crop_name": listing.crop_name if listing else None,
        "variety": listing.variety if listing else None,
        "listing_remaining_kg": listing.remaining_quantity_kg if listing else None,
        "buyer_id": b.buyer_id,
        "buyer_name": buyer.organization_name if buyer else "Unknown",
        "farmer_id": b.farmer_id,
        "farmer_name": farmer.full_name if farmer else "Unknown",
        "buyer_requirement_id": b.buyer_requirement_id,
        "requested_quantity_kg": b.requested_quantity_kg,
        "reserved_quantity_kg": b.reserved_quantity_kg,
        "agreed_quantity_kg": b.agreed_quantity_kg,
        "reference_market_price_per_kg": b.reference_market_price_per_kg,
        "initial_offer_price_per_kg": b.initial_offer_price_per_kg,
        "current_offer_price_per_kg": b.current_offer_price_per_kg,
        "agreed_price_per_kg": b.agreed_price_per_kg,
        "booking_status": b.booking_status,
        "last_offered_by": b.last_offered_by,
        "delivery_location": b.delivery_location,
        "expected_delivery_date": b.expected_delivery_date,
        "converted_order_id": b.converted_order_id,
        "cancellation_reason": b.cancellation_reason,
        "notes": b.notes,
        "is_demo": b.is_demo,
        "created_at": b.created_at.isoformat() if b.created_at else None,
        "offers": [
            {
                "id": o.id,
                "offered_by_role": o.offered_by_role,
                "offered_by_name": o.offered_by_name,
                "offer_type": o.offer_type,
                "proposed_quantity_kg": o.proposed_quantity_kg,
                "proposed_price_per_kg": o.proposed_price_per_kg,
                "message": o.message,
                "created_at": o.created_at.isoformat() if o.created_at else None,
            }
            for o in offers
        ],
    }


@router.get("/harvest-listings")
def list_harvest_listings(
    farmer_id: Optional[int] = Query(default=None),
    crop_name: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(HarvestListing)
    if farmer_id:
        q = q.filter(HarvestListing.farmer_id == farmer_id)
    if crop_name and crop_name.lower() != "all":
        q = q.filter(HarvestListing.crop_name.ilike(f"%{crop_name}%"))
    if status_filter and status_filter.lower() != "all":
        q = q.filter(HarvestListing.listing_status == status_filter)
    rows = q.order_by(HarvestListing.id.desc()).all()
    return [_serialize_listing(db, row) for row in rows]


@router.post("/harvest-listings", status_code=status.HTTP_201_CREATED)
def create_harvest_listing(
    payload: HarvestListingCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own:
            raise HTTPException(status_code=404, detail="Farmer profile not found")
        target_farmer_id = own.id
    elif current_user.role in {"fpo_staff", "admin"}:
        if not payload.farmer_id:
            raise HTTPException(status_code=400, detail="farmer_id is required when staff publishes a harvest listing")
        verify_farmer_access(db, current_user, payload.farmer_id)
        target_farmer_id = payload.farmer_id
    else:
        raise HTTPException(status_code=403, detail="Only farmers or FPO staff can publish harvest listings")

    if payload.crop_id:
        crop = db.query(Crop).filter(Crop.id == payload.crop_id, Crop.farmer_id == target_farmer_id).first()
        if not crop:
            raise HTTPException(status_code=404, detail="Linked crop not found for this farmer")

    code = f"HST-{datetime.now(timezone.utc).year}-{secrets.token_hex(3).upper()}"
    listing = HarvestListing(
        listing_code=code,
        farmer_id=target_farmer_id,
        farm_id=payload.farm_id,
        crop_id=payload.crop_id,
        crop_name=payload.crop_name,
        crop_name_ta=payload.crop_name_ta,
        variety=payload.variety,
        quality_grade=payload.quality_grade,
        expected_harvest_date=payload.expected_harvest_date,
        harvest_location=payload.harvest_location,
        district=payload.district,
        total_available_kg=round(payload.total_available_kg, 2),
        booked_quantity_kg=0.0,
        remaining_quantity_kg=round(payload.total_available_kg, 2),
        reference_market_price_per_kg=payload.reference_market_price_per_kg,
        expected_price_per_kg=payload.expected_price_per_kg,
        listing_status="open",
        notes=payload.notes,
        is_demo=False,
    )
    db.add(listing)
    db.flush()
    record_audit_log(
        db,
        entity_type="harvest_listing",
        entity_id=listing.id,
        action="created",
        actor=current_user,
        details={"listing_code": code, "total_available_kg": listing.total_available_kg},
    )
    db.commit()
    db.refresh(listing)
    return _serialize_listing(db, listing)


@router.get("/pre-orders")
def list_pre_order_bookings(
    harvest_listing_id: Optional[int] = Query(default=None),
    buyer_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(PreOrderBooking)
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own:
            return []
        q = q.filter(PreOrderBooking.farmer_id == own.id)
    elif current_user.role == "buyer":
        buyer = (
            db.query(Buyer).filter(Buyer.user_id == current_user.id).first()
            or (db.query(Buyer).filter(Buyer.email == current_user.email).first() if current_user.email else None)
        )
        if not buyer:
            return []
        q = q.filter(PreOrderBooking.buyer_id == buyer.id)
    elif buyer_id:
        q = q.filter(PreOrderBooking.buyer_id == buyer_id)

    if harvest_listing_id:
        q = q.filter(PreOrderBooking.harvest_listing_id == harvest_listing_id)
    rows = q.order_by(PreOrderBooking.id.desc()).all()
    return [_serialize_booking(db, row) for row in rows]


def _resolve_buyer_for_booking(db: Session, current_user: User, requested_buyer_id: Optional[int]) -> Buyer:
    if current_user.role == "buyer":
        buyer = (
            db.query(Buyer).filter(Buyer.user_id == current_user.id).first()
            or (db.query(Buyer).filter(Buyer.email == current_user.email).first() if current_user.email else None)
            or (db.query(Buyer).filter(Buyer.phone == current_user.phone).first() if current_user.phone else None)
        )
        if not buyer:
            raise HTTPException(status_code=404, detail="Buyer profile not found for current user")
        if requested_buyer_id and requested_buyer_id != buyer.id:
            raise HTTPException(status_code=403, detail="Cannot create pre-order for another buyer")
        return buyer
    if current_user.role in {"fpo_staff", "admin"}:
        if not requested_buyer_id:
            raise HTTPException(status_code=400, detail="buyer_id is required")
        buyer = db.query(Buyer).filter(Buyer.id == requested_buyer_id).first()
        if not buyer:
            raise HTTPException(status_code=404, detail="Buyer not found")
        return buyer
    raise HTTPException(status_code=403, detail="Only buyers or FPO coordinators can initiate pre-order bookings")


@router.post("/pre-orders", status_code=status.HTTP_201_CREATED)
def create_pre_order_booking(
    payload: PreOrderBookingCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    buyer = _resolve_buyer_for_booking(db, current_user, payload.buyer_id)

    if payload.idempotency_key:
        existing_idem = (
            db.query(PreOrderBooking)
            .filter(PreOrderBooking.idempotency_key == payload.idempotency_key)
            .first()
        )
        if existing_idem:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Duplicate pre-order booking prevented (key already used for {existing_idem.booking_code}).",
            )

    listing = db.query(HarvestListing).filter(HarvestListing.id == payload.harvest_listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Harvest listing not found")

    active_dup = (
        db.query(PreOrderBooking)
        .filter(
            PreOrderBooking.harvest_listing_id == listing.id,
            PreOrderBooking.buyer_id == buyer.id,
            PreOrderBooking.booking_status.in_(["requested", "negotiating", "confirmed"]),
        )
        .first()
    )
    if active_dup:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Duplicate active booking prevented ({active_dup.booking_code}). Negotiate or cancel existing booking first.",
        )

    # Atomic conditional quantity reservation against listing
    _atomic_adjust_listing_reservation(db, listing.id, payload.requested_quantity_kg)

    booking = PreOrderBooking(
        booking_code=f"PRE-{datetime.now(timezone.utc).year}-{secrets.randbelow(9000) + 1000}",
        harvest_listing_id=listing.id,
        buyer_id=buyer.id,
        farmer_id=listing.farmer_id,
        buyer_requirement_id=payload.buyer_requirement_id,
        requested_quantity_kg=round(payload.requested_quantity_kg, 2),
        reserved_quantity_kg=round(payload.requested_quantity_kg, 2),
        reference_market_price_per_kg=listing.reference_market_price_per_kg,
        initial_offer_price_per_kg=payload.offer_price_per_kg,
        current_offer_price_per_kg=payload.offer_price_per_kg,
        booking_status="requested",
        last_offered_by=current_user.role,
        delivery_location=payload.delivery_location,
        expected_delivery_date=payload.expected_delivery_date or listing.expected_harvest_date,
        idempotency_key=payload.idempotency_key,
        notes=payload.notes,
        is_demo=False,
    )
    db.add(booking)
    db.flush()

    db.add(
        NegotiationOffer(
            booking_id=booking.id,
            offered_by_user_id=current_user.id,
            offered_by_role=current_user.role,
            offered_by_name=current_user.full_name,
            offer_type="initial_offer",
            proposed_quantity_kg=booking.requested_quantity_kg,
            proposed_price_per_kg=booking.initial_offer_price_per_kg,
            message=payload.notes or "Initial buyer pre-order booking request.",
        )
    )
    record_audit_log(
        db,
        entity_type="pre_order_booking",
        entity_id=booking.id,
        action="created",
        actor=current_user,
        details={
            "booking_code": booking.booking_code,
            "reserved_kg": booking.reserved_quantity_kg,
            "offer_price": booking.initial_offer_price_per_kg,
        },
    )
    db.commit()
    db.refresh(booking)
    return _serialize_booking(db, booking)


def _authorize_booking_participant(db: Session, booking: PreOrderBooking, current_user: User) -> None:
    if current_user.role in {"fpo_staff", "admin"}:
        return
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if own and own.id == booking.farmer_id:
            return
    if current_user.role == "buyer":
        buyer = db.query(Buyer).filter(Buyer.id == booking.buyer_id).first()
        if buyer and (
            buyer.user_id == current_user.id
            or (current_user.email and buyer.email == current_user.email)
            or (current_user.phone and buyer.phone == current_user.phone)
        ):
            return
    raise HTTPException(status_code=403, detail="Not authorized to act on this pre-order booking")


@router.post("/pre-orders/{booking_id}/offers")
def submit_counter_offer(
    booking_id: int,
    payload: CounterOfferCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    booking = db.query(PreOrderBooking).filter(PreOrderBooking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Pre-order booking not found")
    _authorize_booking_participant(db, booking, current_user)

    if booking.booking_status in {"confirmed", "cancelled", "converted_to_order"}:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot negotiate booking in '{booking.booking_status}' status.",
        )

    delta = round(payload.proposed_quantity_kg - booking.reserved_quantity_kg, 2)
    if delta != 0:
        _atomic_adjust_listing_reservation(db, booking.harvest_listing_id, delta)

    booking.requested_quantity_kg = round(payload.proposed_quantity_kg, 2)
    booking.reserved_quantity_kg = round(payload.proposed_quantity_kg, 2)
    booking.current_offer_price_per_kg = payload.proposed_price_per_kg
    booking.booking_status = "negotiating"
    booking.last_offered_by = current_user.role

    db.add(
        NegotiationOffer(
            booking_id=booking.id,
            offered_by_user_id=current_user.id,
            offered_by_role=current_user.role,
            offered_by_name=current_user.full_name,
            offer_type="counter_offer",
            proposed_quantity_kg=booking.requested_quantity_kg,
            proposed_price_per_kg=booking.current_offer_price_per_kg,
            message=payload.message or "Counter-offer submitted.",
        )
    )
    record_audit_log(
        db,
        entity_type="pre_order_booking",
        entity_id=booking.id,
        action="counter_offer",
        actor=current_user,
        details={
            "proposed_quantity_kg": booking.requested_quantity_kg,
            "proposed_price_per_kg": booking.current_offer_price_per_kg,
        },
    )
    db.commit()
    db.refresh(booking)
    return _serialize_booking(db, booking)


@router.post("/pre-orders/{booking_id}/confirm")
def confirm_pre_order_booking(
    booking_id: int,
    payload: BookingActionRequest = BookingActionRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    booking = db.query(PreOrderBooking).filter(PreOrderBooking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Pre-order booking not found")
    _authorize_booking_participant(db, booking, current_user)

    if booking.booking_status in {"cancelled", "converted_to_order"}:
        raise HTTPException(status_code=400, detail=f"Booking already '{booking.booking_status}'.")
    if booking.booking_status == "confirmed":
        return _serialize_booking(db, booking)

    final_qty = round(payload.agreed_quantity_kg or booking.requested_quantity_kg, 2)
    final_price = payload.agreed_price_per_kg or booking.current_offer_price_per_kg
    delta = round(final_qty - booking.reserved_quantity_kg, 2)
    if delta != 0:
        _atomic_adjust_listing_reservation(db, booking.harvest_listing_id, delta)

    booking.agreed_quantity_kg = final_qty
    booking.reserved_quantity_kg = final_qty
    booking.agreed_price_per_kg = final_price
    booking.current_offer_price_per_kg = final_price
    booking.booking_status = "confirmed"

    db.add(
        NegotiationOffer(
            booking_id=booking.id,
            offered_by_user_id=current_user.id,
            offered_by_role=current_user.role,
            offered_by_name=current_user.full_name,
            offer_type="confirmation",
            proposed_quantity_kg=final_qty,
            proposed_price_per_kg=final_price,
            message=payload.reason or "Pre-order quantity and price confirmed.",
        )
    )
    record_audit_log(
        db,
        entity_type="pre_order_booking",
        entity_id=booking.id,
        action="confirmed",
        actor=current_user,
        details={"agreed_quantity_kg": final_qty, "agreed_price_per_kg": final_price},
    )
    db.commit()
    db.refresh(booking)
    return _serialize_booking(db, booking)


@router.post("/pre-orders/{booking_id}/cancel")
def cancel_pre_order_booking(
    booking_id: int,
    payload: BookingActionRequest = BookingActionRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    booking = db.query(PreOrderBooking).filter(PreOrderBooking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Pre-order booking not found")
    _authorize_booking_participant(db, booking, current_user)

    if booking.booking_status == "converted_to_order":
        raise HTTPException(status_code=400, detail="Cannot cancel booking already converted into an order.")
    if booking.booking_status == "cancelled":
        return _serialize_booking(db, booking)

    if booking.reserved_quantity_kg > 0:
        _atomic_adjust_listing_reservation(db, booking.harvest_listing_id, -booking.reserved_quantity_kg)

    booking.reserved_quantity_kg = 0.0
    booking.booking_status = "cancelled"
    booking.cancellation_reason = payload.reason or "Cancelled by participant."

    db.add(
        NegotiationOffer(
            booking_id=booking.id,
            offered_by_user_id=current_user.id,
            offered_by_role=current_user.role,
            offered_by_name=current_user.full_name,
            offer_type="cancellation",
            proposed_quantity_kg=booking.requested_quantity_kg,
            proposed_price_per_kg=booking.current_offer_price_per_kg,
            message=booking.cancellation_reason,
        )
    )
    record_audit_log(
        db,
        entity_type="pre_order_booking",
        entity_id=booking.id,
        action="cancelled",
        actor=current_user,
        details={"reason": booking.cancellation_reason},
    )
    db.commit()
    db.refresh(booking)
    return _serialize_booking(db, booking)


@router.post("/pre-orders/{booking_id}/convert-to-order", status_code=status.HTTP_201_CREATED)
def convert_booking_to_order(
    booking_id: int,
    current_user: User = Depends(require_roles("fpo_staff", "admin", "buyer")),
    db: Session = Depends(get_db),
):
    booking = db.query(PreOrderBooking).filter(PreOrderBooking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Pre-order booking not found")
    _authorize_booking_participant(db, booking, current_user)

    if booking.converted_order_id or booking.booking_status == "converted_to_order":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Pre-order booking has already been converted to an order.",
        )
    if booking.booking_status != "confirmed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Booking must be 'confirmed' before converting to order (currently '{booking.booking_status}').",
        )

    listing = db.query(HarvestListing).filter(HarvestListing.id == booking.harvest_listing_id).first()
    qty = booking.agreed_quantity_kg or booking.requested_quantity_kg
    price = booking.agreed_price_per_kg or booking.current_offer_price_per_kg
    total = round(qty * price, 2)

    order = Order(
        order_code=f"ORD-{datetime.now(timezone.utc).year}-{secrets.randbelow(9000) + 1000}",
        buyer_requirement_id=booking.buyer_requirement_id,
        buyer_id=booking.buyer_id,
        farmer_id=booking.farmer_id,
        crop_name=listing.crop_name if listing else "Produce",
        quantity_kg=qty,
        agreed_price_per_kg=price,
        total_amount=total,
        delivery_location=booking.delivery_location,
        transport_status="pending",
        order_status="confirmed",
        is_demo=False,
    )
    db.add(order)
    db.flush()

    settings = get_settings()
    db.add(
        LogisticsUpdate(
            order_id=order.id,
            location=listing.harvest_location if listing else "Farmer Location",
            transport_status="pending",
            notes=f"Converted from confirmed pre-order {booking.booking_code}.",
            updated_by=current_user.full_name,
        )
    )
    db.add(
        Payment(
            payment_code=f"PAY-{datetime.now(timezone.utc).year}-{secrets.randbelow(9000) + 1000}",
            order_id=order.id,
            farmer_id=booking.farmer_id,
            buyer_id=booking.buyer_id,
            total_amount=total,
            paid_amount=0.0,
            pending_amount=total,
            payment_status="pending",
            provider_configured=settings.PAYMENT_PROVIDER != "tracking_only",
            notes=f"Settlement initialized from pre-order {booking.booking_code} (tracking only).",
            is_demo=False,
        )
    )

    booking.booking_status = "converted_to_order"
    booking.converted_order_id = order.id

    db.add(
        NegotiationOffer(
            booking_id=booking.id,
            offered_by_user_id=current_user.id,
            offered_by_role=current_user.role,
            offered_by_name=current_user.full_name,
            offer_type="conversion",
            proposed_quantity_kg=qty,
            proposed_price_per_kg=price,
            message=f"Converted to confirmed order {order.order_code}.",
        )
    )
    record_audit_log(
        db,
        entity_type="pre_order_booking",
        entity_id=booking.id,
        action="converted_to_order",
        actor=current_user,
        details={"order_id": order.id, "order_code": order.order_code, "total_amount": total},
    )
    db.commit()
    db.refresh(booking)
    return {
        "booking": _serialize_booking(db, booking),
        "order_id": order.id,
        "order_code": order.order_code,
        "total_amount": order.total_amount,
    }
