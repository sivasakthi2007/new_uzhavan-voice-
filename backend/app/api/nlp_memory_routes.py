"""NLP, Conversation Engine, Farm Memory, and Agricultural Knowledge RAG routes."""
import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.security import get_current_user, get_farmer_for_user, require_roles, verify_farmer_access
from app.database.session import get_db
from app.models.entities import Conversation, ConversationMessage, User
from app.schemas.domain import (
    ConversationTurnRequest,
    ConversationTurnResponse,
    KnowledgeSearchRequest,
    MemoryRetrieveRequest,
    MemorySaveRequest,
    NLPAnalysisResult,
    NLPAnalyzeRequest,
)
from app.services.conversation.engine import ConversationEngine
from app.services.knowledge.rag_service import KnowledgeService
from app.services.memory.memory_service import FarmMemoryService
from app.services.nlp.provider import NLPProviderService


router = APIRouter(prefix="/api", tags=["nlp-memory-knowledge"])


def _resolve_farmer_for_request(db: Session, current_user: User, requested_farmer_id: Optional[int]):
    if current_user.role == "farmer":
        own = get_farmer_for_user(db, current_user)
        if not own:
            raise HTTPException(status_code=404, detail="Farmer profile not found")
        if requested_farmer_id and requested_farmer_id != own.id:
            raise HTTPException(status_code=403, detail="Cannot act on behalf of another farmer")
        return own
    if not requested_farmer_id:
        raise HTTPException(status_code=400, detail="farmer_id is required for FPO staff requests")
    return verify_farmer_access(db, current_user, requested_farmer_id)


@router.post("/nlp/analyze", response_model=NLPAnalysisResult)
def analyze_text(
    payload: NLPAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    nlp = NLPProviderService()
    farm_ctx = None
    if payload.farmer_id:
        verify_farmer_access(db, current_user, payload.farmer_id)
        farm_ctx = FarmMemoryService(db).retrieve_relevant_context(payload.farmer_id, query=payload.message)
    return nlp.analyze(
        message=payload.message,
        expected_field=payload.expected_field,
        known_entities=payload.known_entities,
        farm_context=farm_ctx,
        asr_result=payload.asr_result.model_dump() if payload.asr_result else None,
    )


@router.post("/nlp/extract")
def extract_entities_only(payload: NLPAnalyzeRequest, current_user: User = Depends(get_current_user)):
    res = NLPProviderService().analyze(
        message=payload.message,
        expected_field=payload.expected_field,
        known_entities=payload.known_entities,
    )
    return {
        "intent": res.intent,
        "language": res.language,
        "normalized_message": res.normalized_message,
        "entities": res.entities,
        "provider_mode": res.provider_mode,
        "model_name": res.model_name,
    }


@router.post("/nlp/next-question")
def next_question(payload: NLPAnalyzeRequest, current_user: User = Depends(get_current_user)):
    res = NLPProviderService().analyze(
        message=payload.message,
        expected_field=payload.expected_field,
        known_entities=payload.known_entities,
    )
    return {
        "next_action": res.next_action,
        "clarification_field": res.clarification_field,
        "clarification_question": res.clarification_question,
        "missing_information": res.missing_information,
        "provider_mode": res.provider_mode,
    }


@router.post("/nlp/conversation", response_model=ConversationTurnResponse)
def conversation_turn(
    payload: ConversationTurnRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    farmer = _resolve_farmer_for_request(db, current_user, payload.farmer_id)
    engine = ConversationEngine(db)
    return engine.handle_turn(farmer=farmer, req=payload)


@router.get("/conversations/{conversation_id}")
def get_conversation_detail(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    verify_farmer_access(db, current_user, conv.farmer_id)
    msgs = (
        db.query(ConversationMessage)
        .filter(ConversationMessage.conversation_id == conv.id)
        .order_by(ConversationMessage.id.asc())
        .all()
    )
    return {
        "id": conv.id,
        "farmer_id": conv.farmer_id,
        "crop_id": conv.crop_id,
        "support_case_id": conv.support_case_id,
        "title": conv.title,
        "current_intent": conv.current_intent,
        "language_detected": conv.language_detected,
        "extracted_entities": json.loads(conv.extracted_entities_json or "{}"),
        "questions_asked": json.loads(conv.questions_asked_json or "[]"),
        "missing_information": json.loads(conv.missing_information_json or "[]"),
        "last_question_field": conv.last_question_field,
        "status": conv.status,
        "messages": [
            {
                "id": m.id,
                "sender": m.sender,
                "original_text": m.original_text,
                "normalized_text": m.normalized_text,
                "detected_language": m.detected_language,
                "intent": m.intent,
                "confidence": m.confidence,
                "nlp_provider_used": m.nlp_provider_used,
                "safety_payload": json.loads(m.safety_payload_json) if m.safety_payload_json else None,
                "citations": json.loads(m.citations_json or "[]"),
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in msgs
        ],
    }


@router.get("/memory/{farmer_id}")
def get_farmer_memory(
    farmer_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    verify_farmer_access(db, current_user, farmer_id)
    return FarmMemoryService(db).get_full_memory(farmer_id)


@router.post("/memory/retrieve")
def retrieve_memory(
    payload: MemoryRetrieveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    verify_farmer_access(db, current_user, payload.farmer_id)
    return FarmMemoryService(db).retrieve_relevant_context(
        farmer_id=payload.farmer_id, query=payload.query, crop_name=payload.crop_name
    )


@router.post("/memory/save")
def save_memory(
    payload: MemorySaveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    verify_farmer_access(db, current_user, payload.farmer_id)
    return FarmMemoryService(db).save_memory_note(
        farmer_id=payload.farmer_id,
        entity_type=payload.entity_type,
        title=payload.title,
        details=payload.details,
        crop_id=payload.crop_id,
    )


@router.post("/knowledge/search")
def search_knowledge(
    payload: KnowledgeSearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = KnowledgeService(db)
    citations = service.search(query=payload.query, crop=payload.crop, top_k=payload.top_k)
    return {
        "query": payload.query,
        "count": len(citations),
        "citations": citations,
        "reliable_match_found": len(citations) > 0,
    }


@router.get("/knowledge/documents")
def list_knowledge_documents(
    crop: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs = KnowledgeService(db).list_documents(crop=crop)
    return [
        {
            "id": d.id,
            "doc_code": d.doc_code,
            "title": d.title,
            "title_ta": d.title_ta,
            "issuing_organization": d.issuing_organization,
            "source_url": d.source_url,
            "crop": d.crop,
            "topic": d.topic,
            "language": d.language,
            "publication_date": d.publication_date,
            "verification_status": d.verification_status,
            "content": d.content,
        }
        for d in docs
    ]


@router.post("/knowledge/reindex")
def reindex_knowledge(
    current_user: User = Depends(require_roles("fpo_staff", "expert", "admin")),
    db: Session = Depends(get_db),
):
    return KnowledgeService(db).ingest_verified_corpus(force_reindex=True)
