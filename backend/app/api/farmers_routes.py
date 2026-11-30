"""Farmers, Farms, and Crops REST endpoints with strict RBAC and ownership verification."""
import secrets
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    get_current_user,
    get_farmer_for_user,
    get_optional_user,
    hash_password,
    require_roles,
    verify_farmer_access,
)
from app.database.session import get_db
from app.models.entities import Crop, Farm, FarmResource, Farmer, HarvestRecord, User
from app.repositories.core_repos import FarmCropRepository, FarmerRepository
from app.services.nearby_crops_service import (
    get_farmer_nearby_sharing,
    get_nearby_crop_detail,
    list_nearby_crops,
    update_farmer_nearby_sharing,
)
from app.schemas.domain import (
    CropCreate,
    CropOut,
    CropUpdate,
    FarmCreate,
    FarmOut,
    FarmResourceCreate,
    FarmResourceOut,
    FarmResourceUpdate,
    FarmUpdate,
    FarmerCreate,
    FarmerOut,
    FarmerUpdate,
    HarvestRecordCreate,
    HarvestRecordOut,
    NearbyCropOut,
    NearbyCropsListOut,
    NearbySharingOut,
    NearbySharingUpdate,
)


router = APIRouter(prefix="/api", tags=["farmers-farms-crops"])


@router.get("/farmers", response_model=List[FarmerOut])
def list_farmers(
    search: Optional[str] = Query(default=None),
    village: Optional[str] = Query(default=None),
    crop: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = FarmerRepository(db)
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        return [own] if own else []
    return repo.list(search=search, village=village, crop_name=crop)


@router.post("/farmers", status_code=status.HTTP_201_CREATED)
def create_farmer(
    payload: FarmerCreate,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """
    Create a farmer profile (and linked User account if self-onboarding or created by FPO staff).
    When unauthenticated (self-onboarding in demo/registration mode), returns an auth token for the new farmer.
    """
    settings = get_settings()
    if current_user is None and not settings.DEMO_AUTH_ENABLED:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    if current_user and current_user.role not in ("farmer", "fpo_staff", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only farmers or authorized FPO staff/admin can register a farmer profile",
        )
    if current_user and current_user.role == "farmer":
        existing_own = get_farmer_for_user(db, current_user)
        if existing_own:
            raise HTTPException(status_code=400, detail="This account already has a farmer profile")

    repo = FarmerRepository(db)
    if repo.get_by_phone(payload.phone):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Phone number already registered")

    # Link to existing authenticated farmer user (e.g. post-email-confirmation onboarding)
    # instead of creating a duplicate User row.
    if current_user and current_user.role == "farmer":
        target_user_id = current_user.id
        username = current_user.username
        issued_token = None
    else:
        raw_password = payload.password or secrets.token_urlsafe(12)
        username = f"farmer_{payload.phone}"
        if db.query(User).filter(User.username == username).first():
            username = f"farmer_{payload.phone}_{secrets.token_hex(2)}"

        user = User(
            username=username,
            phone=payload.phone,
            password_hash=hash_password(raw_password),
            role="farmer",
            full_name=payload.full_name,
            preferred_language=payload.preferred_language,
            is_demo=False,
        )
        db.add(user)
        db.flush()
        target_user_id = user.id
        issued_token = (
            create_access_token(
                user_id=user.id,
                role="farmer",
                is_demo_session=(current_user is None),
            )
            if current_user is None
            else None
        )

    member_code = f"FPO-{payload.district[:3].upper()}-{secrets.randbelow(900) + 100}"
    farmer = Farmer(
        user_id=target_user_id,
        full_name=payload.full_name,
        tamil_name=payload.tamil_name,
        phone=payload.phone,
        village=payload.village,
        taluk=payload.taluk,
        district=payload.district,
        state=payload.state,
        preferred_language=payload.preferred_language,
        fpo_member_code=member_code,
        is_demo=False,
    )
    created = FarmerRepository(db).create(farmer)

    return {
        "farmer": FarmerOut.model_validate(created, from_attributes=True),
        "access_token": issued_token,
        "username": username,
    }


@router.get("/farmers/{farmer_id}", response_model=FarmerOut)
def get_farmer(
    farmer_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return verify_farmer_access(db, current_user, farmer_id)


@router.put("/farmers/{farmer_id}", response_model=FarmerOut)
def update_farmer(
    farmer_id: int,
    payload: FarmerUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    farmer = verify_farmer_access(db, current_user, farmer_id)
    repo = FarmerRepository(db)
    return repo.update(farmer, payload.model_dump(exclude_unset=True))


@router.get("/farms", response_model=List[FarmOut])
def list_farms(
    farmer_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = FarmCropRepository(db)
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own:
            return []
        if farmer_id and farmer_id != own.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot view another farmer's farms")
        return repo.list_farms(farmer_id=own.id)
    return repo.list_farms(farmer_id=farmer_id)


@router.post("/farms", response_model=FarmOut, status_code=status.HTTP_201_CREATED)
def create_farm(
    payload: FarmCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own:
            raise HTTPException(status_code=404, detail="Farmer profile not found for current user")
        target_farmer_id = own.id
    else:
        if not payload.farmer_id:
            raise HTTPException(status_code=400, detail="farmer_id is required when FPO staff creates a farm")
        verify_farmer_access(db, current_user, payload.farmer_id)
        target_farmer_id = payload.farmer_id

    farm = Farm(
        farmer_id=target_farmer_id,
        farm_name=payload.farm_name,
        village=payload.village,
        district=payload.district,
        total_area_acres=payload.total_area_acres,
        soil_type=payload.soil_type,
        irrigation_source=payload.irrigation_source,
        is_demo=False,
    )
    return FarmCropRepository(db).create_farm(farm)


@router.put("/farms/{farm_id}", response_model=FarmOut)
def update_farm(
    farm_id: int,
    payload: FarmUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = FarmCropRepository(db)
    farm = repo.get_farm(farm_id)
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    verify_farmer_access(db, current_user, farm.farmer_id)
    return repo.update_farm(farm, payload.model_dump(exclude_unset=True))


@router.get("/crops", response_model=List[CropOut])
def list_crops(
    farmer_id: Optional[int] = Query(default=None),
    farm_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = FarmCropRepository(db)
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own:
            return []
        if farmer_id and farmer_id != own.id:
            raise HTTPException(status_code=403, detail="Cannot view another farmer's crops")
        return repo.list_crops(farmer_id=own.id, farm_id=farm_id)
    return repo.list_crops(farmer_id=farmer_id, farm_id=farm_id)


@router.post("/crops", response_model=CropOut, status_code=status.HTTP_201_CREATED)
def create_crop(
    payload: CropCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = FarmCropRepository(db)
    farm = repo.get_farm(payload.farm_id)
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    verify_farmer_access(db, current_user, farm.farmer_id)

    crop = Crop(
        farm_id=farm.id,
        farmer_id=farm.farmer_id,
        crop_name=payload.crop_name,
        crop_name_ta=payload.crop_name_ta,
        variety=payload.variety,
        area_acres=payload.area_acres,
        sowing_date=payload.sowing_date,
        crop_stage=payload.crop_stage,
        expected_harvest_date=payload.expected_harvest_date,
        irrigation_method=payload.irrigation_method,
        notes=payload.notes,
        is_demo=False,
    )
    return repo.create_crop(crop)


@router.put("/crops/{crop_id}", response_model=CropOut)
def update_crop(
    crop_id: int,
    payload: CropUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = FarmCropRepository(db)
    crop = repo.get_crop(crop_id)
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found")
    verify_farmer_access(db, current_user, crop.farmer_id)
    return repo.update_crop(crop, payload.model_dump(exclude_unset=True))


# --- Farm Resources (Seeds, Fertilizers, Sprayers, Tractors, Irrigation) ---
@router.get("/farm-resources", response_model=List[FarmResourceOut])
def list_farm_resources(
    farmer_id: Optional[int] = Query(default=None),
    category: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(FarmResource)
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own:
            return []
        if farmer_id and farmer_id != own.id:
            raise HTTPException(status_code=403, detail="Cannot view another farmer's resources")
        q = q.filter(or_(FarmResource.farmer_id == own.id, FarmResource.farmer_id.is_(None)))
    elif farmer_id:
        q = q.filter(or_(FarmResource.farmer_id == farmer_id, FarmResource.farmer_id.is_(None)))

    if category and category != "all":
        q = q.filter(FarmResource.category == category)
    return q.order_by(FarmResource.id.desc()).all()


@router.post("/farm-resources", response_model=FarmResourceOut, status_code=status.HTTP_201_CREATED)
def create_farm_resource(
    payload: FarmResourceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own:
            raise HTTPException(status_code=404, detail="Farmer profile not found")
        target_farmer_id = None if payload.ownership_type == "fpo_shared" else own.id
    else:
        target_farmer_id = None if payload.ownership_type == "fpo_shared" else payload.farmer_id

    res = FarmResource(
        farmer_id=target_farmer_id,
        farm_id=payload.farm_id,
        category=payload.category,
        subcategory=payload.subcategory,
        item_name=payload.item_name,
        item_name_ta=payload.item_name_ta,
        ownership_type=payload.ownership_type,
        quantity_label=payload.quantity_label,
        condition_status=payload.condition_status,
        availability_status=payload.availability_status,
        notes=payload.notes,
        is_demo=False,
    )
    db.add(res)
    db.commit()
    db.refresh(res)
    return res


@router.put("/farm-resources/{resource_id}", response_model=FarmResourceOut)
def update_farm_resource(
    resource_id: int,
    payload: FarmResourceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    res = db.query(FarmResource).filter(FarmResource.id == resource_id).first()
    if not res:
        raise HTTPException(status_code=404, detail="Farm resource not found")
    if res.farmer_id is not None:
        verify_farmer_access(db, current_user, res.farmer_id)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(res, k, v)
    db.commit()
    db.refresh(res)
    return res


# --- Harvest Records ---
@router.get("/harvest-records", response_model=List[HarvestRecordOut])
def list_harvest_records(
    farmer_id: Optional[int] = Query(default=None),
    crop_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(HarvestRecord)
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own:
            return []
        if farmer_id and farmer_id != own.id:
            raise HTTPException(status_code=403, detail="Cannot view another farmer's harvest records")
        q = q.filter(HarvestRecord.farmer_id == own.id)
    elif farmer_id:
        q = q.filter(HarvestRecord.farmer_id == farmer_id)

    if crop_id:
        q = q.filter(HarvestRecord.crop_id == crop_id)
    return q.order_by(HarvestRecord.id.desc()).all()


@router.post("/harvest-records", response_model=HarvestRecordOut, status_code=status.HTTP_201_CREATED)
def create_harvest_record(
    payload: HarvestRecordCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own:
            raise HTTPException(status_code=404, detail="Farmer profile not found")
        target_farmer_id = own.id
    else:
        if not payload.farmer_id:
            raise HTTPException(status_code=400, detail="farmer_id is required")
        verify_farmer_access(db, current_user, payload.farmer_id)
        target_farmer_id = payload.farmer_id

    rec = HarvestRecord(
        farmer_id=target_farmer_id,
        farm_id=payload.farm_id,
        crop_id=payload.crop_id,
        crop_name=payload.crop_name,
        variety=payload.variety,
        harvest_date=payload.harvest_date,
        quantity_kg=payload.quantity_kg,
        quality_grade=payload.quality_grade,
        storage_location=payload.storage_location,
        notes=payload.notes,
        is_demo=False,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.get("/nearby-crops", response_model=NearbyCropsListOut)
def get_nearby_crops(
    lat: Optional[float] = Query(default=None, ge=-90.0, le=90.0),
    lng: Optional[float] = Query(default=None, ge=-180.0, le=180.0),
    village: Optional[str] = Query(default=None, max_length=150),
    district: Optional[str] = Query(default=None, max_length=150),
    crop_name: Optional[str] = Query(default=None, max_length=120),
    max_distance_km: float = Query(default=50.0, ge=1.0, le=500.0),
    limit: int = Query(default=12, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(require_roles("farmer", "fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    """List active crops shared by explicitly opted-in nearby farmers."""
    own = get_farmer_for_user(db, current_user) if current_user.role == "farmer" else None
    return list_nearby_crops(
        db,
        viewer_farmer_id=own.id if own else None,
        viewer_lat=lat,
        viewer_lng=lng,
        village=village,
        district=district,
        crop_name=crop_name,
        max_distance_km=max_distance_km,
        limit=limit,
        offset=offset,
    )


@router.get("/nearby-crops/{crop_id}", response_model=NearbyCropOut)
def get_nearby_crop_details(
    crop_id: int,
    lat: Optional[float] = Query(default=None, ge=-90.0, le=90.0),
    lng: Optional[float] = Query(default=None, ge=-180.0, le=180.0),
    _current_user: User = Depends(require_roles("farmer", "fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    """Return permitted public details for a single opted-in crop."""
    detail = get_nearby_crop_detail(db, crop_id, viewer_lat=lat, viewer_lng=lng)
    if not detail:
        raise HTTPException(status_code=404, detail="Nearby crop not found or sharing not enabled")
    return detail


@router.get("/farmers/{farmer_id}/nearby-sharing", response_model=NearbySharingOut)
def read_farmer_nearby_sharing(
    farmer_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    verify_farmer_access(db, current_user, farmer_id)
    return get_farmer_nearby_sharing(db, farmer_id)


@router.put("/farmers/{farmer_id}/nearby-sharing", response_model=NearbySharingOut)
def save_farmer_nearby_sharing(
    farmer_id: int,
    payload: NearbySharingUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    verify_farmer_access(db, current_user, farmer_id)
    try:
        return update_farmer_nearby_sharing(
            db,
            farmer_id,
            share_cultivation_nearby=payload.share_cultivation_nearby,
            share_area_nearby=payload.share_area_nearby,
            nearby_locality_label=payload.nearby_locality_label,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
