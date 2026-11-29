"""
Standalone FastAPI NLP Microservice for UZHAVAN360.
Allows running Qwen/Qwen3-8B inference or Tamil/Tanglish analysis on a separate server/GPU host.

Run standalone:
  uvicorn app.nlp_server:nlp_app --port 8001 --reload
"""
from typing import Any, Dict, List, Optional
from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.schemas.domain import NLPAnalysisResult
from app.services.nlp.provider import NLPProviderService


nlp_app = FastAPI(title="UZHAVAN360 NLP Service", version="1.0.0")
_service = NLPProviderService()


class StandaloneNLPRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    expected_field: Optional[str] = None
    known_entities: Optional[Dict[str, Any]] = None
    questions_asked: List[str] = Field(default_factory=list)
    farm_context: Optional[Dict[str, Any]] = None


@nlp_app.get("/health")
def nlp_health():
    settings = get_settings()
    return {
        "status": "ok",
        "service": "uzhavan360-nlp",
        "nlp_provider": settings.NLP_PROVIDER,
        "nlp_model": settings.NLP_MODEL,
        "live_llm_configured": settings.is_live_nlp_configured,
    }


@nlp_app.post("/analyze", response_model=NLPAnalysisResult)
def analyze_endpoint(payload: StandaloneNLPRequest):
    return _service.analyze(
        message=payload.message,
        expected_field=payload.expected_field,
        known_entities=payload.known_entities,
        questions_asked=payload.questions_asked,
        farm_context=payload.farm_context,
        allow_remote_microservice=False,
    )
