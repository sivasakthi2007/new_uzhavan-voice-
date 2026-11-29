"""P1 Ecosystem Features: Explainable Rule-Based Buyer Matching, Farmer-Buyer Communication & Crop-Wise Income/Expense Ledger."""
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, get_farmer_for_user, verify_farmer_access
from app.database.session import get_db
from app.models.entities import (
    Buyer,
    BuyerRequirement,
    CropLedgerEntry,
    Farmer,
    HarvestListing,
    PreOrderBooking,
    TradeMessage,
    User,
)
from app.schemas.domain import CropLedgerCreate, TradeMessageCreate


router = APIRouter(prefix="/api", tags=["p1-ecosystem-features"])


@router.get("/matching/explainable")
def explainable_buyer_matching(
    requirement_id: Optional[int] = Query(default=None),
    listing_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Explainable rule-based matching between open HarvestListings and BuyerRequirements.
    Produces transparent rule points & human-readable reason strings without opaque black boxes.
    """
    req_q = db.query(BuyerRequirement, Buyer).join(Buyer, BuyerRequirement.buyer_id == Buyer.id)
    if requirement_id:
        req_q = req_q.filter(BuyerRequirement.id == requirement_id)
    reqs = req_q.all()

    lst_q = db.query(HarvestListing).filter(HarvestListing.remaining_quantity_kg > 0)
    if listing_id:
        lst_q = lst_q.filter(HarvestListing.id == listing_id)
    listings = lst_q.all()

    matches: List[Dict[str, Any]] = []
    for req, buyer in reqs:
        for lst in listings:
            score = 0
            explanations: List[str] = []

            crop_req = req.crop_name.lower().strip()
            crop_lst = lst.crop_name.lower().strip()
            if crop_req == crop_lst:
                score += 40
                explanations.append(f"Exact crop match ({lst.crop_name}: +40 pts)")
            elif crop_req in crop_lst or crop_lst in crop_req:
                score += 25
                explanations.append(f"Related crop match ({lst.crop_name} ~ {req.crop_name}: +25 pts)")
            else:
                continue  # Don't suggest mismatched crops

            if req.variety and lst.variety and req.variety.lower() == lst.variety.lower():
                score += 5
                explanations.append(f"Exact variety match ({lst.variety}: +5 pts)")

            if buyer.district.lower() == lst.district.lower():
                score += 20
                explanations.append(f"Same district logistics fit ({lst.district}: +20 pts)")
            else:
                score += 8
                explanations.append(f"Inter-district cluster ({lst.district} -> {buyer.district}: +8 pts)")

            if lst.remaining_quantity_kg >= req.quantity_kg:
                score += 20
                explanations.append(
                    f"Full quantity coverage ({lst.remaining_quantity_kg} kg >= {req.quantity_kg} kg needed: +20 pts)"
                )
            else:
                score += 10
                explanations.append(
                    f"Partial supply contribution ({lst.remaining_quantity_kg} kg of {req.quantity_kg} kg: +10 pts)"
                )

            if req.buyer_offer_price_per_kg >= lst.expected_price_per_kg:
                score += 15
                explanations.append(
                    f"Buyer offer (Rs {req.buyer_offer_price_per_kg}/kg) meets farmer asking price (Rs {lst.expected_price_per_kg}/kg: +15 pts)"
                )
            else:
                gap = round(lst.expected_price_per_kg - req.buyer_offer_price_per_kg, 2)
                score += 7 if gap <= 2.0 else 2
                explanations.append(
                    f"Negotiable price gap of Rs {gap}/kg (Offer Rs {req.buyer_offer_price_per_kg} vs Ask Rs {lst.expected_price_per_kg})"
                )

            if lst.expected_harvest_date <= req.expected_delivery_date:
                explanations.append(
                    f"Harvest timeline ready before delivery ({lst.expected_harvest_date} <= {req.expected_delivery_date})"
                )

            farmer = db.query(Farmer).filter(Farmer.id == lst.farmer_id).first()
            matches.append(
                {
                    "requirement_id": req.id,
                    "buyer_id": buyer.id,
                    "buyer_name": buyer.organization_name,
                    "listing_id": lst.id,
                    "listing_code": lst.listing_code,
                    "farmer_id": lst.farmer_id,
                    "farmer_name": farmer.full_name if farmer else "Unknown",
                    "crop_name": lst.crop_name,
                    "variety": lst.variety,
                    "remaining_quantity_kg": lst.remaining_quantity_kg,
                    "buyer_offer_price_per_kg": req.buyer_offer_price_per_kg,
                    "expected_price_per_kg": lst.expected_price_per_kg,
                    "match_score": min(100, score),
                    "match_grade": "Strong Match" if score >= 80 else "Good Fit",
                    "explanations": explanations,
                }
            )

    matches.sort(key=lambda m: m["match_score"], reverse=True)
    return matches


def _authorize_trade_thread(
    db: Session,
    current_user: User,
    booking_id: Optional[int],
    harvest_listing_id: Optional[int],
) -> None:
    if current_user.role in {"fpo_staff", "admin"}:
        return
    if booking_id:
        b = db.query(PreOrderBooking).filter(PreOrderBooking.id == booking_id).first()
        if not b:
            raise HTTPException(status_code=404, detail="Booking not found")
        if current_user.role == "farmer":
            own = get_farmer_for_user(db, current_user)
            if own and own.id == b.farmer_id:
                return
        if current_user.role == "buyer":
            buyer = db.query(Buyer).filter(Buyer.user_id == current_user.id).first()
            if buyer and buyer.id == b.buyer_id:
                return
        raise HTTPException(status_code=403, detail="Not authorized for this booking conversation")
    if harvest_listing_id:
        lst = db.query(HarvestListing).filter(HarvestListing.id == harvest_listing_id).first()
        if not lst:
            raise HTTPException(status_code=404, detail="Listing not found")
        if current_user.role == "farmer":
            own = get_farmer_for_user(db, current_user)
            if own and own.id == lst.farmer_id:
                return
        if current_user.role == "buyer":
            return  # Verified or registered buyers can inquire on open listings
        raise HTTPException(status_code=403, detail="Not authorized for this listing conversation")
    raise HTTPException(status_code=400, detail="Either booking_id or harvest_listing_id is required")


@router.get("/trade-messages")
def list_trade_messages(
    booking_id: Optional[int] = Query(default=None),
    harvest_listing_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _authorize_trade_thread(db, current_user, booking_id, harvest_listing_id)
    q = db.query(TradeMessage)
    if booking_id:
        q = q.filter(TradeMessage.booking_id == booking_id)
    if harvest_listing_id:
        q = q.filter(TradeMessage.harvest_listing_id == harvest_listing_id)
    rows = q.order_by(TradeMessage.id.asc()).all()
    return [
        {
            "id": m.id,
            "booking_id": m.booking_id,
            "harvest_listing_id": m.harvest_listing_id,
            "sender_role": m.sender_role,
            "sender_name": m.sender_name,
            "message": m.message,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        }
        for m in rows
    ]


@router.post("/trade-messages", status_code=status.HTTP_201_CREATED)
def send_trade_message(
    payload: TradeMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _authorize_trade_thread(db, current_user, payload.booking_id, payload.harvest_listing_id)
    msg = TradeMessage(
        booking_id=payload.booking_id,
        harvest_listing_id=payload.harvest_listing_id,
        sender_user_id=current_user.id,
        sender_role=current_user.role,
        sender_name=current_user.full_name,
        message=payload.message,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return {
        "id": msg.id,
        "booking_id": msg.booking_id,
        "harvest_listing_id": msg.harvest_listing_id,
        "sender_role": msg.sender_role,
        "sender_name": msg.sender_name,
        "message": msg.message,
        "created_at": msg.created_at.isoformat() if msg.created_at else None,
    }


@router.get("/crop-ledger")
def list_crop_ledger(
    farmer_id: Optional[int] = Query(default=None),
    crop_name: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(CropLedgerEntry)
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own:
            return {"entries": [], "crop_summary": []}
        if farmer_id and farmer_id != own.id:
            raise HTTPException(status_code=403, detail="Cannot view another farmer's ledger")
        q = q.filter(CropLedgerEntry.farmer_id == own.id)
    elif farmer_id:
        q = q.filter(CropLedgerEntry.farmer_id == farmer_id)

    if crop_name:
        q = q.filter(CropLedgerEntry.crop_name.ilike(f"%{crop_name}%"))

    rows = q.order_by(CropLedgerEntry.entry_date.desc(), CropLedgerEntry.id.desc()).all()
    by_crop: Dict[str, Dict[str, float]] = {}
    for r in rows:
        bucket = by_crop.setdefault(r.crop_name, {"income": 0.0, "expense": 0.0})
        bucket[r.entry_type] += float(r.amount)

    summary = [
        {
            "crop_name": cn,
            "total_income": round(vals["income"], 2),
            "total_expense": round(vals["expense"], 2),
            "net_profit": round(vals["income"] - vals["expense"], 2),
        }
        for cn, vals in sorted(by_crop.items())
    ]

    return {
        "entries": [
            {
                "id": r.id,
                "farmer_id": r.farmer_id,
                "crop_id": r.crop_id,
                "crop_name": r.crop_name,
                "entry_type": r.entry_type,
                "category": r.category,
                "amount": r.amount,
                "entry_date": r.entry_date,
                "notes": r.notes,
            }
            for r in rows
        ],
        "crop_summary": summary,
    }


@router.post("/crop-ledger", status_code=status.HTTP_201_CREATED)
def add_crop_ledger_entry(
    payload: CropLedgerCreate,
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
            raise HTTPException(status_code=400, detail="farmer_id is required")
        verify_farmer_access(db, current_user, payload.farmer_id)
        target_farmer_id = payload.farmer_id
    else:
        raise HTTPException(status_code=403, detail="Only farmers or FPO staff can log crop ledger entries")

    entry = CropLedgerEntry(
        farmer_id=target_farmer_id,
        crop_id=payload.crop_id,
        crop_name=payload.crop_name,
        entry_type=payload.entry_type,
        category=payload.category,
        amount=round(payload.amount, 2),
        entry_date=payload.entry_date,
        notes=payload.notes,
        is_demo=False,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return {"id": entry.id, "crop_name": entry.crop_name, "entry_type": entry.entry_type, "amount": entry.amount}
