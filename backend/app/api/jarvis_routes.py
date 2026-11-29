"""Global JARVIS AI Voice Intelligence & Vocabulary API routes."""
import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_roles
from app.database.session import get_db
from app.models.entities import User
from app.services.jarvis.command_registry import get_cached_command_registry
from app.services.jarvis.vocabulary_audit import scan_codebase_vocabulary
from app.services.jarvis.word_intelligence import get_unknown_terms
from app.services.jarvis.jarvis_service import (
    JarvisIntelligenceService,
    clear_session,
    get_session_snapshot,
)
from app.services.jarvis.tool_registry import ROUTE_REGISTRY, get_public_tool_catalog
from app.services.jarvis.vocabulary_registry import get_vocabulary, register_vocabulary_terms


logger = logging.getLogger("uzhavan360.jarvis")
router = APIRouter(prefix="/api/jarvis", tags=["global-jarvis"])


class JarvisTurnRequest(BaseModel):
    message: str = ""
    session_id: Optional[str] = None
    current_route: Optional[str] = None
    current_tab: Optional[str] = None
    channel: str = "smartphone_web"
    asr_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    audio_quality: Optional[Dict[str, Any]] = None
    confirm_action: Optional[bool] = None
    farmer_id: Optional[int] = None


class VocabularyAddRequest(BaseModel):
    category: str
    key: str
    entry: Any


@router.post("/turn")
def jarvis_turn(
    payload: JarvisTurnRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        svc = JarvisIntelligenceService(db)
        return svc.handle_turn(
            user=current_user,
            message=payload.message,
            session_id=payload.session_id,
            current_route=payload.current_route,
            current_tab=payload.current_tab,
            channel=payload.channel,
            asr_confidence=payload.asr_confidence,
            audio_quality=payload.audio_quality,
            confirm_action=payload.confirm_action,
            farmer_id=payload.farmer_id,
        )
    except PermissionError as exc:
        raise HTTPException(
            status_code=403,
            detail={"error_code": "PERMISSION_DENIED", "message": str(exc)},
        )
    except SQLAlchemyError:
        logger.exception("Database error during JARVIS turn")
        raise HTTPException(
            status_code=503,
            detail={
                "error_code": "DATABASE_UNAVAILABLE",
                "message": "Database temporarily unavailable. Please try again.",
            },
        )
    except Exception:
        logger.exception("Unhandled error during JARVIS turn")
        raise HTTPException(
            status_code=500,
            detail={
                "error_code": "INTERNAL_VOICE_ERROR",
                "message": "Voice assistant encountered an internal error. Please retry or use typed Tamil/Tanglish input.",
            },
        )


@router.get("/session")
def jarvis_session(
    session_id: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
):
    return get_session_snapshot(current_user, session_id)


@router.delete("/session")
def reset_jarvis_session(
    session_id: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
):
    clear_session(current_user, session_id)
    return {"cleared": True}


@router.get("/tools")
def jarvis_tools(current_user: User = Depends(get_current_user)):
    authorized_routes = {
        k: v for k, v in ROUTE_REGISTRY.items() if current_user.role in v["roles"]
    }
    return {
        "role": current_user.role,
        "tools": get_public_tool_catalog(current_user.role),
        "routes": authorized_routes,
    }


@router.get("/vocabulary")
def jarvis_vocabulary(current_user: User = Depends(get_current_user)):
    return get_vocabulary()


@router.get("/commands")
def jarvis_commands(current_user: User = Depends(get_current_user)):
    cmds = [c for c in get_cached_command_registry() if current_user.role in c["roles"]]
    return {"role": current_user.role, "count": len(cmds), "commands": cmds}


@router.get("/vocabulary/audit")
def jarvis_vocabulary_audit(current_user: User = Depends(get_current_user)):
    return scan_codebase_vocabulary()


@router.get("/unknown-terms")
def jarvis_unknown_terms(current_user: User = Depends(require_roles("fpo_staff", "expert", "admin"))):
    return {"unknown_terms": get_unknown_terms()}


@router.post("/vocabulary")
def add_jarvis_vocabulary(
    payload: VocabularyAddRequest,
    current_user: User = Depends(require_roles("fpo_staff", "expert", "admin")),
):
    if not payload.category.strip() or not payload.key.strip():
        raise HTTPException(status_code=400, detail="category and key are required")
    updated = register_vocabulary_terms(payload.category.strip(), payload.key.strip(), payload.entry)
    return {"updated": True, "vocabulary": updated}
