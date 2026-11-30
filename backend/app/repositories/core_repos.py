"""Repository layer abstracting SQLAlchemy queries so PostgreSQL/Supabase can replace SQLite cleanly."""
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import func, or_, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.entities import (
    AggregationGroup,
    AggregationItem,
    Buyer,
    BuyerRequirement,
    CaseUpdate,
    Conversation,
    ConversationMessage,
    Crop,
    Expert,
    ExpertAssignment,
    Farm,
    Farmer,
    Feedback,
    KnowledgeChunk,
    KnowledgeDocument,
    LogisticsUpdate,
    Order,
    Payment,
    SupportCase,
    SyncRecord,
    User,
)


def _record_sync(db: Session, entity_type: str, entity_id: int, operation: str, payload: Dict[str, Any]) -> None:
    """Append an entry to V-LINK sync_records for local-first offline tracking."""
    sync_rec = SyncRecord(
        entity_type=entity_type,
        entity_id=entity_id,
        operation=operation,
        payload_json=json.dumps(payload, default=str, ensure_ascii=False),
        sync_status="local_only",
        remote_target=None,
    )
    db.add(sync_rec)


def generate_farmer_code() -> str:
    """Generate a collision-resistant FRM-{UUID4} code fitting VARCHAR(40)."""
    return f"FRM-{uuid.uuid4().hex.upper()}"


class FarmerRepository:
    def __init__(self, db: Session):
        self.db = db

    def list(
        self,
        search: Optional[str] = None,
        village: Optional[str] = None,
        crop_name: Optional[str] = None,
    ) -> List[Farmer]:
        query = self.db.query(Farmer)
        if search:
            like = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    Farmer.full_name.ilike(like),
                    Farmer.tamil_name.ilike(like),
                    Farmer.village.ilike(like),
                    Farmer.phone.ilike(like),
                    Farmer.fpo_member_code.ilike(like),
                )
            )
        if village:
            query = query.filter(Farmer.village.ilike(f"%{village.strip()}%"))
        if crop_name:
            query = query.join(Crop, Crop.farmer_id == Farmer.id).filter(
                Crop.crop_name.ilike(f"%{crop_name.strip()}%")
            ).distinct()
        return query.order_by(Farmer.id.desc()).all()

    def get(self, farmer_id: int) -> Optional[Farmer]:
        return self.db.query(Farmer).filter(Farmer.id == farmer_id).first()

    def get_by_phone(self, phone: str) -> Optional[Farmer]:
        return self.db.query(Farmer).filter(Farmer.phone == phone).first()

    def create(self, farmer: Farmer, *, commit: bool = True, record_sync: bool = True) -> Farmer:
        dialect_name = self.db.bind.dialect.name if self.db.bind is not None else ""
        if dialect_name == "postgresql":
            insert_sql = text(
                """
                INSERT INTO public.farmers (
                    user_id, farmer_code, full_name, tamil_name, phone,
                    village, taluk, district, state, preferred_language,
                    fpo_member_code, assigned_fpo_officer_id, is_active, is_demo
                ) VALUES (
                    :user_id, :farmer_code, :full_name, :tamil_name, :phone,
                    :village, :taluk, :district, :state, :preferred_language,
                    :fpo_member_code, :assigned_fpo_officer_id, :is_active, :is_demo
                )
                RETURNING id
                """
            )
            new_id = None
            for attempt in range(3):
                params = {
                    "user_id": farmer.user_id,
                    "farmer_code": generate_farmer_code(),
                    "full_name": farmer.full_name,
                    "tamil_name": farmer.tamil_name,
                    "phone": farmer.phone,
                    "village": farmer.village,
                    "taluk": farmer.taluk,
                    "district": farmer.district,
                    "state": farmer.state or "Tamil Nadu",
                    "preferred_language": farmer.preferred_language or "ta",
                    "fpo_member_code": farmer.fpo_member_code,
                    "assigned_fpo_officer_id": farmer.assigned_fpo_officer_id,
                    "is_active": True if farmer.is_active is None else farmer.is_active,
                    "is_demo": False if farmer.is_demo is None else farmer.is_demo,
                }
                try:
                    with self.db.begin_nested():
                        new_id = self.db.execute(insert_sql, params).scalar_one()
                    break
                except IntegrityError as exc:
                    err_msg = str(getattr(exc, "orig", exc)).lower()
                    if "farmer_code" in err_msg and attempt < 2:
                        continue
                    raise
            created = self.get(new_id)
            if created is None:
                raise RuntimeError("Failed to load newly created Farmer record")
        else:
            self.db.add(farmer)
            self.db.flush()
            created = farmer

        if record_sync:
            _record_sync(
                self.db,
                "farmer",
                created.id,
                "create",
                {"full_name": created.full_name, "village": created.village, "district": created.district},
            )
        if commit:
            self.db.commit()
            self.db.refresh(created)
        return created

    def update(self, farmer: Farmer, updates: Dict[str, Any]) -> Farmer:
        for k, v in updates.items():
            if v is not None and hasattr(farmer, k):
                setattr(farmer, k, v)
        self.db.flush()
        _record_sync(self.db, "farmer", farmer.id, "update", updates)
        self.db.commit()
        self.db.refresh(farmer)
        return farmer


class FarmCropRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_farms(self, farmer_id: Optional[int] = None) -> List[Farm]:
        q = self.db.query(Farm)
        if farmer_id is not None:
            q = q.filter(Farm.farmer_id == farmer_id)
        return q.order_by(Farm.id.desc()).all()

    def get_farm(self, farm_id: int) -> Optional[Farm]:
        return self.db.query(Farm).filter(Farm.id == farm_id).first()

    def create_farm(self, farm: Farm) -> Farm:
        self.db.add(farm)
        self.db.flush()
        _record_sync(self.db, "farm", farm.id, "create", {"farm_name": farm.farm_name, "village": farm.village})
        self.db.commit()
        self.db.refresh(farm)
        return farm

    def update_farm(self, farm: Farm, updates: Dict[str, Any]) -> Farm:
        for k, v in updates.items():
            if v is not None and hasattr(farm, k):
                setattr(farm, k, v)
        self.db.flush()
        _record_sync(self.db, "farm", farm.id, "update", updates)
        self.db.commit()
        self.db.refresh(farm)
        return farm

    def list_crops(self, farmer_id: Optional[int] = None, farm_id: Optional[int] = None) -> List[Crop]:
        q = self.db.query(Crop)
        if farmer_id is not None:
            q = q.filter(Crop.farmer_id == farmer_id)
        if farm_id is not None:
            q = q.filter(Crop.farm_id == farm_id)
        return q.order_by(Crop.id.desc()).all()

    def get_crop(self, crop_id: int) -> Optional[Crop]:
        return self.db.query(Crop).filter(Crop.id == crop_id).first()

    def create_crop(self, crop: Crop) -> Crop:
        self.db.add(crop)
        self.db.flush()
        _record_sync(self.db, "crop", crop.id, "create", {"crop_name": crop.crop_name, "variety": crop.variety})
        self.db.commit()
        self.db.refresh(crop)
        return crop

    def update_crop(self, crop: Crop, updates: Dict[str, Any]) -> Crop:
        for k, v in updates.items():
            if v is not None and hasattr(crop, k):
                setattr(crop, k, v)
        self.db.flush()
        _record_sync(self.db, "crop", crop.id, "update", updates)
        self.db.commit()
        self.db.refresh(crop)
        return crop


class ConversationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, conversation_id: int) -> Optional[Conversation]:
        return self.db.query(Conversation).filter(Conversation.id == conversation_id).first()

    def list_by_farmer(self, farmer_id: int, limit: int = 25) -> List[Conversation]:
        return (
            self.db.query(Conversation)
            .filter(Conversation.farmer_id == farmer_id)
            .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
            .limit(limit)
            .all()
        )

    def create(self, conv: Conversation) -> Conversation:
        self.db.add(conv)
        self.db.commit()
        self.db.refresh(conv)
        return conv

    def add_message(self, msg: ConversationMessage) -> ConversationMessage:
        self.db.add(msg)
        self.db.commit()
        self.db.refresh(msg)
        return msg

    def get_messages(self, conversation_id: int) -> List[ConversationMessage]:
        return (
            self.db.query(ConversationMessage)
            .filter(ConversationMessage.conversation_id == conversation_id)
            .order_by(ConversationMessage.id.asc())
            .all()
        )


class SupportCaseRepository:
    def __init__(self, db: Session):
        self.db = db

    def list(
        self,
        farmer_id: Optional[int] = None,
        status: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[SupportCase]:
        q = self.db.query(SupportCase)
        if farmer_id is not None:
            q = q.filter(SupportCase.farmer_id == farmer_id)
        if status and status != "All":
            q = q.filter(SupportCase.status == status)
        if search:
            like = f"%{search.strip()}%"
            q = q.filter(
                or_(
                    SupportCase.case_code.ilike(like),
                    SupportCase.crop_name.ilike(like),
                    SupportCase.problem_title.ilike(like),
                    SupportCase.original_message.ilike(like),
                )
            )
        return q.order_by(SupportCase.updated_at.desc(), SupportCase.id.desc()).all()

    def get(self, case_id: int) -> Optional[SupportCase]:
        return self.db.query(SupportCase).filter(SupportCase.id == case_id).first()

    def next_case_code(self) -> str:
        year = datetime.now(timezone.utc).year
        count = self.db.query(func.count(SupportCase.id)).scalar() or 0
        return f"UZH-{year}-{count + 1:04d}"

    def create(self, case: SupportCase, initial_update: Optional[CaseUpdate] = None) -> SupportCase:
        self.db.add(case)
        self.db.flush()
        if initial_update:
            initial_update.support_case_id = case.id
            self.db.add(initial_update)
        _record_sync(
            self.db,
            "support_case",
            case.id,
            "create",
            {"case_code": case.case_code, "crop_name": case.crop_name, "status": case.status},
        )
        self.db.commit()
        self.db.refresh(case)
        return case

    def add_update(self, update: CaseUpdate) -> CaseUpdate:
        self.db.add(update)
        self.db.flush()
        _record_sync(
            self.db,
            "case_update",
            update.id,
            "create",
            {"support_case_id": update.support_case_id, "update_type": update.update_type},
        )
        self.db.commit()
        self.db.refresh(update)
        return update


class ExpertRepository:
    def __init__(self, db: Session):
        self.db = db

    def list(self) -> List[Expert]:
        return self.db.query(Expert).order_by(Expert.id.asc()).all()

    def get(self, expert_id: int) -> Optional[Expert]:
        return self.db.query(Expert).filter(Expert.id == expert_id).first()

    def create(self, expert: Expert) -> Expert:
        self.db.add(expert)
        self.db.commit()
        self.db.refresh(expert)
        return expert

    def update(self, expert: Expert, updates: Dict[str, Any]) -> Expert:
        for k, v in updates.items():
            if v is not None and hasattr(expert, k):
                setattr(expert, k, v)
        self.db.commit()
        self.db.refresh(expert)
        return expert
