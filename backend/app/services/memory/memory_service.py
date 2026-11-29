"""Persistent Farm Memory Engine — strict per-farmer isolation and traceable timeline."""
import json
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.entities import (
    CaseUpdate,
    Conversation,
    ConversationMessage,
    Crop,
    ExpertAssignment,
    Farm,
    Farmer,
    SupportCase,
)


class FarmMemoryService:
    """Manages farmer-specific agricultural memory across farms, crops, conversations, and cases."""

    def __init__(self, db: Session):
        self.db = db

    def get_full_memory(self, farmer_id: int) -> Dict[str, Any]:
        farmer = self.db.query(Farmer).filter(Farmer.id == farmer_id).first()
        if not farmer:
            return {}

        farms = self.db.query(Farm).filter(Farm.farmer_id == farmer_id).order_by(Farm.id.desc()).all()
        crops = self.db.query(Crop).filter(Crop.farmer_id == farmer_id).order_by(Crop.id.desc()).all()
        conversations = (
            self.db.query(Conversation)
            .filter(Conversation.farmer_id == farmer_id)
            .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
            .all()
        )
        cases = (
            self.db.query(SupportCase)
            .filter(SupportCase.farmer_id == farmer_id)
            .order_by(SupportCase.updated_at.desc(), SupportCase.id.desc())
            .all()
        )

        # Build traceable timeline across crops, conversations, cases, and expert assignments
        timeline: List[Dict[str, Any]] = []
        for c in crops:
            timeline.append(
                {
                    "event_type": "crop_record",
                    "id": c.id,
                    "title": f"{c.crop_name} ({c.variety or 'Local'})",
                    "summary": f"Area: {c.area_acres} acres | Stage: {c.crop_stage or 'Recorded'} | Status: {c.status}",
                    "timestamp": c.created_at.isoformat() if c.created_at else "",
                }
            )

        for conv in conversations:
            entities = json.loads(conv.extracted_entities_json or "{}")
            timeline.append(
                {
                    "event_type": "conversation",
                    "id": conv.id,
                    "title": conv.title,
                    "summary": f"Intent: {conv.current_intent} | Entities: {entities}",
                    "status": conv.status,
                    "timestamp": conv.updated_at.isoformat() if conv.updated_at else "",
                }
            )

        for case in cases:
            assignments = (
                self.db.query(ExpertAssignment)
                .filter(ExpertAssignment.support_case_id == case.id)
                .all()
            )
            updates = (
                self.db.query(CaseUpdate)
                .filter(CaseUpdate.support_case_id == case.id, CaseUpdate.is_internal == False)  # noqa: E712
                .order_by(CaseUpdate.id.asc())
                .all()
            )
            timeline.append(
                {
                    "event_type": "support_case",
                    "id": case.id,
                    "case_code": case.case_code,
                    "title": f"{case.case_code}: {case.problem_title}",
                    "summary": case.verified_guidance_summary or case.original_message,
                    "status": case.status,
                    "expert_referred": len(assignments) > 0,
                    "updates_count": len(updates),
                    "timestamp": case.updated_at.isoformat() if case.updated_at else "",
                }
            )

        timeline.sort(key=lambda x: x.get("timestamp", ""), reverse=True)

        open_cases = [c for c in cases if c.status != "Resolved"]
        return {
            "farmer": {
                "id": farmer.id,
                "full_name": farmer.full_name,
                "tamil_name": farmer.tamil_name,
                "phone": farmer.phone,
                "village": farmer.village,
                "district": farmer.district,
                "preferred_language": farmer.preferred_language,
                "fpo_member_code": farmer.fpo_member_code,
            },
            "farms": [
                {
                    "id": fm.id,
                    "farm_name": fm.farm_name,
                    "village": fm.village,
                    "district": fm.district,
                    "total_area_acres": fm.total_area_acres,
                    "soil_type": fm.soil_type,
                    "irrigation_source": fm.irrigation_source,
                }
                for fm in farms
            ],
            "crops": [
                {
                    "id": cp.id,
                    "farm_id": cp.farm_id,
                    "crop_name": cp.crop_name,
                    "crop_name_ta": cp.crop_name_ta,
                    "variety": cp.variety,
                    "area_acres": cp.area_acres,
                    "sowing_date": cp.sowing_date,
                    "crop_stage": cp.crop_stage,
                    "expected_harvest_date": cp.expected_harvest_date,
                    "irrigation_method": cp.irrigation_method,
                    "status": cp.status,
                    "notes": cp.notes,
                }
                for cp in crops
            ],
            "open_cases": [
                {
                    "id": cs.id,
                    "case_code": cs.case_code,
                    "crop_name": cs.crop_name,
                    "problem_title": cs.problem_title,
                    "status": cs.status,
                    "updated_at": cs.updated_at.isoformat() if cs.updated_at else "",
                }
                for cs in open_cases
            ],
            "support_cases": [
                {
                    "id": cs.id,
                    "case_code": cs.case_code,
                    "crop_name": cs.crop_name,
                    "problem_title": cs.problem_title,
                    "status": cs.status,
                    "verified_guidance_summary": cs.verified_guidance_summary,
                    "created_at": cs.created_at.isoformat() if cs.created_at else "",
                }
                for cs in cases
            ],
            "conversations": [
                {
                    "id": cv.id,
                    "title": cv.title,
                    "current_intent": cv.current_intent,
                    "status": cv.status,
                    "extracted_entities": json.loads(cv.extracted_entities_json or "{}"),
                    "updated_at": cv.updated_at.isoformat() if cv.updated_at else "",
                }
                for cv in conversations
            ],
            "timeline": timeline,
        }

    def retrieve_relevant_context(
        self,
        farmer_id: int,
        query: Optional[str] = None,
        crop_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Retrieve targeted context for a conversation turn without mixing farmers."""
        memory = self.get_full_memory(farmer_id)
        if not memory:
            return {"active_crops": [], "related_open_cases": [], "village": None, "district": None}

        active_crops = [c for c in memory["crops"] if c["status"] == "active"]
        if crop_name:
            matching_crops = [c for c in active_crops if crop_name.lower() in c["crop_name"].lower()]
            if matching_crops:
                active_crops = matching_crops

        open_cases = memory["open_cases"]
        if crop_name:
            related = [cs for cs in open_cases if crop_name.lower() in cs["crop_name"].lower()]
        elif query:
            q = query.lower()
            matched = [
                cs
                for cs in open_cases
                if cs["crop_name"].lower() in q or any(w in cs["problem_title"].lower() for w in q.split() if len(w) > 3)
            ]
            # Fall back to all open cases for this farmer (e.g., Tamil query "நேத்து சொன்ன பிரச்சினை")
            related = matched if matched else open_cases
        else:
            related = open_cases

        return {
            "farmer_name": memory["farmer"]["full_name"],
            "village": memory["farmer"]["village"],
            "district": memory["farmer"]["district"],
            "active_crops": active_crops[:5],
            "related_open_cases": related[:5],
        }

    def save_memory_note(
        self,
        farmer_id: int,
        entity_type: str,
        title: str,
        details: Dict[str, Any],
        crop_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Allow farmer to inspect and correct saved crop notes or record farm observations."""
        if entity_type == "correction" and crop_id:
            crop = self.db.query(Crop).filter(Crop.id == crop_id, Crop.farmer_id == farmer_id).first()
            if crop:
                for field in ["crop_stage", "variety", "irrigation_method", "notes", "sowing_date", "expected_harvest_date"]:
                    if field in details and details[field] is not None:
                        setattr(crop, field, details[field])
                self.db.commit()
                self.db.refresh(crop)
                return {"saved": True, "updated_crop_id": crop.id}

        conv = Conversation(
            farmer_id=farmer_id,
            crop_id=crop_id,
            title=title,
            current_intent="farm_information",
            language_detected="ta",
            extracted_entities_json=json.dumps(details, ensure_ascii=False),
            status="resolved",
        )
        self.db.add(conv)
        self.db.flush()
        self.db.add(
            ConversationMessage(
                conversation_id=conv.id,
                sender="farmer",
                original_text=f"{title}: {json.dumps(details, ensure_ascii=False)}",
                normalized_text=title,
                detected_language="ta",
                intent="farm_information",
                confidence=1.0,
                nlp_provider_used="farmer_memory_entry",
            )
        )
        self.db.commit()
        return {"saved": True, "conversation_id": conv.id}
