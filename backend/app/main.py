"""UZHAVAN360 Main FastAPI Application."""
import errno
import logging
import os
import socket
import ssl
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api import (
    aggregation_ops_routes,
    auth_routes,
    buyer_portal_routes,
    cases_experts_routes,
    ecosystem_routes,
    farmers_routes,
    finance_ops_routes,
    ivr_multichannel_routes,
    jarvis_routes,
    nlp_memory_routes,
    p1_features_routes,
    preorder_routes,
    support_contacts_routes,
    transporter_routes,
)
from app.core.config import get_settings
from app.core.security import check_rate_limit
from app.database.migrator import run_migrations
from app.database.seed import (
    seed_demo_data,
    seed_ecosystem_roles,
    seed_ivr_multichannel_demo,
    seed_preorder_demo_data,
    seed_supplemental_resources_and_harvests,
    seed_support_contacts,
)
from app.database.session import SessionLocal, engine
from app.services.knowledge.rag_service import KnowledgeService


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger("uzhavan360")


def _is_truthy_env(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"true", "1", "yes"}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    logger.info("Running UZHAVAN360 database migrations...")
    run_migrations()

    db = SessionLocal()
    try:
        if _is_truthy_env("KNOWLEDGE_INGEST_ON_STARTUP", default=False):
            kb_stats = KnowledgeService(db).ingest_verified_corpus(force_reindex=False)
            logger.info("Verified knowledge corpus ingestion executed: %s", kb_stats)
        else:
            logger.info(
                "Verified knowledge corpus ingestion skipped (KNOWLEDGE_INGEST_ON_STARTUP is disabled)."
            )
        if settings.DEMO_DATA_AUTO_SEED:
            seeded = seed_demo_data(db)
            sup_seeded = seed_supplemental_resources_and_harvests(db)
            pre_seeded = seed_preorder_demo_data(db)
            role_seeded = seed_ecosystem_roles(db)
            contacts_seeded = seed_support_contacts(db)
            ivr_seeded = seed_ivr_multichannel_demo(db)
            logger.info(
                "Demo seed status: %s (resources/harvests=%s, preorders=%s, roles=%s, contacts=%s, ivr=%s)",
                "seeded" if seeded else "already_present",
                sup_seeded,
                pre_seeded,
                role_seeded,
                contacts_seeded,
                ivr_seeded,
            )
    finally:
        db.close()
    yield


settings = get_settings()
app = FastAPI(
    title="UZHAVAN360 API",
    description="Tamil-First, Voice-First Agricultural Intelligence & FPO Coordination Ecosystem",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_and_size_middleware(request: Request, call_next):
    # Enforce max request body size
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > settings.MAX_REQUEST_BODY_BYTES:
        return JSONResponse(status_code=413, content={"detail": "Request payload too large"})

    # Apply lightweight rate limit check on API endpoints
    if request.url.path.startswith("/api/"):
        try:
            check_rate_limit(request)
        except Exception as exc:
            if hasattr(exc, "status_code"):
                return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
            raise

    response: Response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


def _extract_sqlstate(exc: BaseException) -> str:
    """Safely extract SQLSTATE/pgcode without stringifying the exception."""
    orig = getattr(exc, "orig", None)
    for candidate in (exc, orig):
        if candidate is None:
            continue
        for attr in ("sqlstate", "pgcode"):
            value = getattr(candidate, attr, None)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return "unknown"


def _iter_exception_chain(exc: BaseException):
    """Yield exc and its unique linked .orig / __cause__ / __context__ exceptions."""
    queue = [exc]
    seen = set()
    while queue:
        current = queue.pop(0)
        if current is None or id(current) in seen:
            continue
        seen.add(id(current))
        yield current
        for attr in ("orig", "__cause__", "__context__"):
            nxt = getattr(current, attr, None)
            if isinstance(nxt, BaseException) and id(nxt) not in seen:
                queue.append(nxt)


def _classify_db_error(exc: BaseException) -> str:
    """Map a database exception chain to a safe allowlisted failure category."""
    sqlstate = _extract_sqlstate(exc)
    if sqlstate in {"28P01", "28000"}:
        return "authentication_failed"

    chain = list(_iter_exception_chain(exc))
    text_blob = " ".join(str(item).lower() for item in chain)

    if any(
        marker in text_blob
        for marker in (
            "tenant or user not found",
            "server login has been failing",
            "circuit breaker",
            "pgbouncer",
            "pooler",
            "db_termination",
            "too many clients",
            "max client",
        )
    ):
        return "pooler_configuration_error"

    if any(
        marker in text_blob
        for marker in (
            "password authentication failed",
            "authentication failed",
            "no pg_hba.conf entry",
            "invalid password",
        )
    ):
        return "authentication_failed"

    if any(isinstance(item, socket.gaierror) for item in chain) or any(
        marker in text_blob
        for marker in (
            "name or service not known",
            "nodename nor servname provided",
            "temporary failure in name resolution",
            "getaddrinfo failed",
            "could not translate host name",
        )
    ):
        return "dns_resolution_failed"

    if any(getattr(item, "errno", None) in {errno.ENETUNREACH, errno.EHOSTUNREACH} for item in chain) or any(
        marker in text_blob
        for marker in ("network is unreachable", "no route to host", "cannot assign requested address")
    ):
        return "network_unreachable"

    if any(
        isinstance(item, (TimeoutError, socket.timeout)) or getattr(item, "errno", None) == errno.ETIMEDOUT
        for item in chain
    ) or any(marker in text_blob for marker in ("timeout expired", "connection timed out", "timed out")):
        return "connection_timeout"

    if any(
        isinstance(item, ConnectionRefusedError) or getattr(item, "errno", None) == errno.ECONNREFUSED
        for item in chain
    ) or "connection refused" in text_blob:
        return "connection_refused"

    if any(isinstance(item, ssl.SSLError) for item in chain) or any(
        marker in text_blob
        for marker in ("ssl", "tls", "certificate", "wrong version number", "handshake")
    ):
        return "ssl_error"

    return "unknown_connection_error"


@app.get("/api/health")
def health_check():
    db_ok = False
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception as exc:
        logger.error(
            "Health check database connection failed: exc_type=%s sqlstate=%s category=%s",
            type(exc).__name__,
            _extract_sqlstate(exc),
            _classify_db_error(exc),
        )
        db_ok = False

    return {
        "status": "healthy" if db_ok else "degraded",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database": "connected" if db_ok else "disconnected",
        "database_dialect": "sqlite" if settings.DATABASE_URL.startswith("sqlite") else "postgresql" if settings.is_postgres_configured else "external_sql",
        "supabase_configured": settings.is_supabase_configured,
        "supabase_auth_enabled": settings.SUPABASE_AUTH_ENABLED,
        "nlp_provider": settings.NLP_PROVIDER,
        "nlp_model": settings.NLP_MODEL,
        "live_nlp_configured": settings.is_live_nlp_configured,
        "asr_provider": settings.ASR_PROVIDER,
        "tts_provider": settings.TTS_PROVIDER,
    }


@app.get("/api/supabase/status")
async def supabase_status():
    """Report live Supabase project reachability and whether schema tables are applied."""
    from app.core.supabase_client import check_supabase_schema_status

    return await check_supabase_schema_status()


app.include_router(auth_routes.router)
app.include_router(farmers_routes.router)
app.include_router(nlp_memory_routes.router)
app.include_router(cases_experts_routes.router)
app.include_router(ecosystem_routes.router)
app.include_router(preorder_routes.router)
app.include_router(aggregation_ops_routes.router)
app.include_router(finance_ops_routes.router)
app.include_router(transporter_routes.router)
app.include_router(buyer_portal_routes.router)
app.include_router(p1_features_routes.router)
app.include_router(support_contacts_routes.router)
app.include_router(jarvis_routes.router)
app.include_router(ivr_multichannel_routes.router)
