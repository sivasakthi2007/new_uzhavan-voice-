"""Support Cases and Expert Coordination endpoints with strict visibility & RBAC."""
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, get_farmer_for_user, require_roles, verify_farmer_access
from app.database.session import get_db
from app.models.entities import (
    CaseUpdate,
    Conversation,
    Expert,
    ExpertAssignment,
    Farmer,
    SupportCase,
    User,
)
from app.repositories.core_repos import ExpertRepository, SupportCaseRepository
from app.schemas.domain import (
    AssignExpertRequest,
    CaseUpdateCreate,
    ExpertCreate,
    ExpertUpdate,
    SupportCaseCreate,
    SupportCaseUpdate,
)


router = APIRouter(prefix="/api", tags=["cases-and-experts"])


def _serialize_case(db: Session, case: SupportCase, include_internal: bool = False) -> Dict[str, Any]:
    farmer = db.query(Farmer).filter(Farmer.id == case.farmer_id).first()
    updates_q = db.query(CaseUpdate).filter(CaseUpdate.support_case_id == case.id)
    if not include_internal:
        updates_q = updates_q.filter(CaseUpdate.is_internal == False)  # noqa: E712
    updates = updates_q.order_by(CaseUpdate.id.asc()).all()

    assignments = (
        db.query(ExpertAssignment, Expert)
        .join(Expert, ExpertAssignment.expert_id == Expert.id)
        .filter(ExpertAssignment.support_case_id == case.id)
        .order_by(ExpertAssignment.id.desc())
        .all()
    )

    return {
        "id": case.id,
        "case_code": case.case_code,
        "farmer_id": case.farmer_id,
        "farmer_name": farmer.full_name if farmer else "Unknown",
        "farmer_tamil_name": farmer.tamil_name if farmer else None,
        "farmer_village": farmer.village if farmer else None,
        "farmer_district": farmer.district if farmer else None,
        "farmer_phone": farmer.phone if farmer else None,
        "farm_id": case.farm_id,
        "crop_id": case.crop_id,
        "conversation_id": case.conversation_id,
        "crop_name": case.crop_name,
        "problem_title": case.problem_title,
        "original_message": case.original_message,
        "transcript": case.transcript,
        "normalized_summary": case.normalized_summary,
        "extracted_details": json.loads(case.extracted_details_json or "{}"),
        "symptoms": json.loads(case.symptoms_json or "[]"),
        "follow_up_answers": json.loads(case.follow_up_answers_json or "{}"),
        "verified_guidance_summary": case.verified_guidance_summary,
        "requires_expert": case.requires_expert,
        "priority": case.priority,
        "status": case.status,
        "is_demo": case.is_demo,
        "created_at": case.created_at.isoformat() if case.created_at else None,
        "updated_at": case.updated_at.isoformat() if case.updated_at else None,
        "assigned_experts": [
            {
                "assignment_id": a.id,
                "expert_id": exp.id,
                "expert_name": exp.full_name,
                "expert_tamil_name": exp.tamil_name,
                "specialization": exp.specialization,
                "organization": exp.organization,
                "assignment_notes": a.assignment_notes,
                "expert_recommendation": a.expert_recommendation,
                "status": a.status,
                "assigned_at": a.assigned_at.isoformat() if a.assigned_at else None,
            }
            for a, exp in assignments
        ],
        "updates": [
            {
                "id": u.id,
                "author_role": u.author_role,
                "author_name": u.author_name,
                "update_type": u.update_type,
                "message": u.message,
                "is_internal": u.is_internal,
                "previous_status": u.previous_status,
                "new_status": u.new_status,
                "created_at": u.created_at.isoformat() if u.created_at else None,
            }
            for u in updates
        ],
    }


@router.get("/cases")
def list_cases(
    farmer_id: Optional[int] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = SupportCaseRepository(db)
    include_internal = current_user.role in {"fpo_staff", "expert", "admin"}
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own:
            return []
        if farmer_id and farmer_id != own.id:
            raise HTTPException(status_code=403, detail="Cannot view another farmer's support cases")
        cases = repo.list(farmer_id=own.id, status=status_filter, search=search)
    else:
        cases = repo.list(farmer_id=farmer_id, status=status_filter, search=search)

    return [_serialize_case(db, c, include_internal=include_internal) for c in cases]


@router.post("/cases", status_code=status.HTTP_201_CREATED)
def create_case(
    payload: SupportCaseCreate,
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

    repo = SupportCaseRepository(db)
    case = SupportCase(
        case_code=repo.next_case_code(),
        farmer_id=target_farmer_id,
        farm_id=payload.farm_id,
        crop_id=payload.crop_id,
        conversation_id=payload.conversation_id,
        crop_name=payload.crop_name,
        problem_title=payload.problem_title,
        original_message=payload.original_message,
        transcript=payload.transcript or payload.original_message,
        normalized_summary=payload.normalized_summary,
        extracted_details_json=json.dumps(payload.extracted_details, ensure_ascii=False),
        symptoms_json=json.dumps(payload.symptoms, ensure_ascii=False),
        follow_up_answers_json=json.dumps(payload.follow_up_answers, ensure_ascii=False),
        verified_guidance_summary=payload.verified_guidance_summary,
        requires_expert=payload.requires_expert,
        priority=payload.priority,
        status="New",
        is_demo=False,
    )
    initial_update = CaseUpdate(
        author_user_id=current_user.id,
        author_role=current_user.role,
        author_name=current_user.full_name,
        update_type="guidance",
        message="Support case created and queued for FPO review.",
        is_internal=False,
        new_status="New",
    )
    created = repo.create(case, initial_update=initial_update)

    if payload.conversation_id:
        conv = db.query(Conversation).filter(Conversation.id == payload.conversation_id).first()
        if conv and conv.farmer_id == target_farmer_id:
            conv.support_case_id = created.id
            conv.status = "escalated"
            db.commit()

    return _serialize_case(db, created, include_internal=current_user.role != "farmer")


@router.get("/cases/{case_id}")
def get_case(
    case_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    case = SupportCaseRepository(db).get(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Support case not found")
    verify_farmer_access(db, current_user, case.farmer_id)
    return _serialize_case(db, case, include_internal=current_user.role != "farmer")


@router.put("/cases/{case_id}")
def update_case(
    case_id: int,
    payload: SupportCaseUpdate,
    current_user: User = Depends(require_roles("fpo_staff", "expert", "admin")),
    db: Session = Depends(get_db),
):
    repo = SupportCaseRepository(db)
    case = repo.get(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Support case not found")

    prev_status = case.status
    if payload.status and payload.status != prev_status:
        case.status = payload.status
        repo.add_update(
            CaseUpdate(
                support_case_id=case.id,
                author_user_id=current_user.id,
                author_role=current_user.role,
                author_name=current_user.full_name,
                update_type="status_change",
                message=f"Case status updated from {prev_status} to {payload.status}.",
                is_internal=False,
                previous_status=prev_status,
                new_status=payload.status,
            )
        )
    if payload.priority:
        case.priority = payload.priority
    if payload.verified_guidance_summary is not None:
        case.verified_guidance_summary = payload.verified_guidance_summary

    db.commit()
    db.refresh(case)
    return _serialize_case(db, case, include_internal=True)


@router.post("/cases/{case_id}/updates")
def add_case_update(
    case_id: int,
    payload: CaseUpdateCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = SupportCaseRepository(db)
    case = repo.get(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Support case not found")
    verify_farmer_access(db, current_user, case.farmer_id)

    if current_user.role == "farmer":
        # Farmers can only submit non-internal follow-ups
        is_internal = False
        update_type = "farmer_followup"
        new_status = case.status
        if case.status == "Waiting for Farmer":
            new_status = "Under Review"
    else:
        is_internal = payload.is_internal
        update_type = payload.update_type
        new_status = payload.new_status or case.status

    prev_status = case.status
    if new_status != prev_status:
        case.status = new_status

    upd = CaseUpdate(
        support_case_id=case.id,
        author_user_id=current_user.id,
        author_role=current_user.role,
        author_name=current_user.full_name,
        update_type=update_type,
        message=payload.message,
        is_internal=is_internal,
        previous_status=prev_status if new_status != prev_status else None,
        new_status=new_status if new_status != prev_status else None,
    )
    repo.add_update(upd)
    db.commit()
    db.refresh(case)
    return _serialize_case(db, case, include_internal=current_user.role != "farmer")


@router.post("/cases/{case_id}/assign")
def assign_expert(
    case_id: int,
    payload: AssignExpertRequest,
    current_user: User = Depends(require_roles("fpo_staff", "expert", "admin")),
    db: Session = Depends(get_db),
):
    repo = SupportCaseRepository(db)
    case = repo.get(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Support case not found")

    expert = ExpertRepository(db).get(payload.expert_id)
    if not expert:
        raise HTTPException(status_code=404, detail="Expert not found")

    prev_status = case.status
    case.status = payload.update_status_to

    assignment = ExpertAssignment(
        support_case_id=case.id,
        expert_id=expert.id,
        assigned_by_user_id=current_user.id,
        assignment_notes=payload.assignment_notes,
        status="assigned",
        assigned_at=datetime.now(timezone.utc),
    )
    db.add(assignment)
    db.add(
        CaseUpdate(
            support_case_id=case.id,
            author_user_id=current_user.id,
            author_role=current_user.role,
            author_name=current_user.full_name,
            update_type="assignment",
            message=f"Assigned to {expert.full_name} ({expert.specialization}). {payload.assignment_notes or ''}".strip(),
            is_internal=False,
            previous_status=prev_status,
            new_status=payload.update_status_to,
        )
    )
    db.commit()
    db.refresh(case)
    return _serialize_case(db, case, include_internal=True)


@router.get("/experts")
def list_experts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    experts = ExpertRepository(db).list()
    result = []
    for exp in experts:
        assignments = db.query(ExpertAssignment).filter(ExpertAssignment.expert_id == exp.id).all()
        pending_count = 0
        for a in assignments:
            sc = db.query(SupportCase).filter(SupportCase.id == a.support_case_id).first()
            if sc and sc.status != "Resolved":
                pending_count += 1
        result.append(
            {
                "id": exp.id,
                "full_name": exp.full_name,
                "tamil_name": exp.tamil_name,
                "specialization": exp.specialization,
                "organization": exp.organization,
                "phone": exp.phone,
                "email": exp.email,
                "district_coverage": exp.district_coverage,
                "languages": json.loads(exp.languages_json or '["ta","en"]'),
                "availability_status": exp.availability_status,
                "assigned_cases_count": len(assignments),
                "pending_cases_count": pending_count,
                "is_demo": exp.is_demo,
            }
        )
    return result


@router.post("/experts", status_code=status.HTTP_201_CREATED)
def create_expert(
    payload: ExpertCreate,
    current_user: User = Depends(require_roles("fpo_staff", "admin")),
    db: Session = Depends(get_db),
):
    exp = Expert(
        full_name=payload.full_name,
        tamil_name=payload.tamil_name,
        specialization=payload.specialization,
        organization=payload.organization,
        phone=payload.phone,
        email=payload.email,
        district_coverage=payload.district_coverage,
        languages_json=json.dumps(payload.languages),
        availability_status=payload.availability_status,
        is_demo=False,
    )
    created = ExpertRepository(db).create(exp)
    return {"id": created.id, "full_name": created.full_name, "availability_status": created.availability_status}


@router.put("/experts/{expert_id}")
def update_expert(
    expert_id: int,
    payload: ExpertUpdate,
    current_user: User = Depends(require_roles("fpo_staff", "expert", "admin")),
    db: Session = Depends(get_db),
):
    repo = ExpertRepository(db)
    exp = repo.get(expert_id)
    if not exp:
        raise HTTPException(status_code=404, detail="Expert not found")
    updated = repo.update(exp, payload.model_dump(exclude_unset=True))
    return {"id": updated.id, "full_name": updated.full_name, "availability_status": updated.availability_status}
