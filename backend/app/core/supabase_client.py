"""Supabase REST and Auth HTTP client for UZHAVAN360.

Uses environment-configured SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, and
SUPABASE_SECRET_KEY via Settings. Never hardcodes project credentials.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional
import uuid

import httpx

from app.core.config import Settings, get_settings

ALLOWED_APP_ROLES = {"farmer", "fpo_staff", "expert", "buyer", "transporter", "admin"}


@dataclass
class SupabaseUserClaims:
    """Verified user identity extracted from Supabase Auth."""

    supabase_uid: str
    email: Optional[str]
    phone: Optional[str]
    full_name: str
    role: str
    raw_user: Dict[str, Any]


def normalize_supabase_role(raw_role: Optional[str]) -> str:
    """Map Supabase app_metadata/user_metadata role strings to UZHAVAN360 roles."""
    candidate = (raw_role or "").strip().lower()
    if candidate in ALLOWED_APP_ROLES:
        return candidate
    if candidate in {"fpo", "officer", "staff"}:
        return "fpo_staff"
    if candidate in {"agronomist", "advisor"}:
        return "expert"
    if candidate in {"logistics", "driver"}:
        return "transporter"
    return "farmer"


def _build_supabase_headers(settings: Settings, bearer_token: Optional[str] = None) -> Dict[str, str]:
    api_key = settings.SUPABASE_SECRET_KEY.strip() or settings.SUPABASE_PUBLISHABLE_KEY.strip()
    headers: Dict[str, str] = {
        "apikey": api_key,
        "Accept": "application/json",
    }
    if bearer_token:
        headers["Authorization"] = f"Bearer {bearer_token}"
    elif api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


async def verify_supabase_access_token(
    access_token: str,
    settings: Optional[Settings] = None,
    transport: Optional[httpx.AsyncBaseTransport] = None,
) -> SupabaseUserClaims:
    """Verify a Supabase Auth JWT by calling GET /auth/v1/user."""
    cfg = settings or get_settings()
    base_url = cfg.SUPABASE_URL.strip().rstrip("/")
    if not base_url or not cfg.is_supabase_configured:
        raise ValueError("Supabase is not configured in environment variables")
    if not access_token or not access_token.strip():
        raise ValueError("Supabase access token is required")

    url = f"{base_url}/auth/v1/user"
    headers = _build_supabase_headers(cfg, bearer_token=access_token.strip())
    async with httpx.AsyncClient(timeout=10.0, transport=transport) as client:
        resp = await client.get(url, headers=headers)

    if resp.status_code != 200:
        raise PermissionError(f"Supabase Auth token rejected (status {resp.status_code})")

    payload = resp.json()
    uid = str(payload.get("id") or "").strip()
    if not uid:
        raise PermissionError("Supabase Auth response missing user id")
    try:
        uid = str(uuid.UUID(uid))
    except ValueError as exc:
        raise PermissionError("Supabase Auth response contained invalid UUID") from exc

    app_meta = payload.get("app_metadata") or {}
    user_meta = payload.get("user_metadata") or {}
    # Security: trust roles strictly from server-controlled app_metadata, never user_metadata
    raw_role = app_meta.get("uzhavan_role") or app_meta.get("role")
    full_name = (
        user_meta.get("full_name")
        or user_meta.get("name")
        or payload.get("email")
        or payload.get("phone")
        or "UZHAVAN User"
    )
    return SupabaseUserClaims(
        supabase_uid=uid,
        email=payload.get("email"),
        phone=payload.get("phone"),
        full_name=str(full_name).strip(),
        role=normalize_supabase_role(raw_role),
        raw_user=payload,
    )


async def check_supabase_schema_status(
    settings: Optional[Settings] = None,
    transport: Optional[httpx.AsyncBaseTransport] = None,
) -> Dict[str, Any]:
    """Check Supabase REST OpenAPI endpoint and report whether tables are applied."""
    cfg = settings or get_settings()
    base_url = cfg.SUPABASE_URL.strip().rstrip("/")
    if not cfg.is_supabase_configured or not base_url:
        return {
            "configured": False,
            "reachable": False,
            "postgres_configured": cfg.is_postgres_configured,
            "auth_enabled": cfg.SUPABASE_AUTH_ENABLED,
            "tables_applied": False,
            "exposed_table_count": 0,
            "message": "SUPABASE_URL and SUPABASE_SECRET_KEY/PUBLISHABLE_KEY are not configured.",
        }

    url = f"{base_url}/rest/v1/"
    headers = _build_supabase_headers(cfg)
    try:
        async with httpx.AsyncClient(timeout=10.0, transport=transport) as client:
            resp = await client.get(url, headers=headers)
        if resp.status_code != 200:
            return {
                "configured": True,
                "reachable": False,
                "postgres_configured": cfg.is_postgres_configured,
                "auth_enabled": cfg.SUPABASE_AUTH_ENABLED,
                "tables_applied": False,
                "exposed_table_count": 0,
                "status_code": resp.status_code,
                "message": f"Supabase REST endpoint returned HTTP {resp.status_code}.",
            }
        spec = resp.json()
        paths = [p for p in (spec.get("paths") or {}).keys() if p != "/"]
        return {
            "configured": True,
            "reachable": True,
            "postgres_configured": cfg.is_postgres_configured,
            "auth_enabled": cfg.SUPABASE_AUTH_ENABLED,
            "tables_applied": len(paths) > 0,
            "exposed_table_count": len(paths),
            "sample_tables": [p.lstrip("/") for p in paths[:10]],
            "message": (
                f"Supabase reachable with {len(paths)} exposed REST paths."
                if paths
                else "Supabase reachable, but 0 tables are applied yet. Run supabase/migrations/*.sql in Supabase SQL Editor."
            ),
        }
    except Exception as exc:
        return {
            "configured": True,
            "reachable": False,
            "postgres_configured": cfg.is_postgres_configured,
            "auth_enabled": cfg.SUPABASE_AUTH_ENABLED,
            "tables_applied": False,
            "exposed_table_count": 0,
            "message": f"Failed to reach Supabase REST endpoint: {exc}",
        }
