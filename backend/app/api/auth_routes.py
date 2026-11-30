"""Authentication endpoints with clean boundary between real password auth, Supabase Auth, and demo role access."""
import re
import secrets
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    bearer_scheme,
    create_access_token,
    get_current_user,
    get_farmer_for_user,
    hash_password,
    revoke_token,
    verify_password,
)
from app.core.supabase_client import verify_supabase_access_token
from app.database.session import get_db
from app.models.entities import Buyer, Farmer, Transporter, User
from app.repositories.core_repos import FarmerRepository
from app.schemas.domain import AuthResponse, DemoLoginRequest, LoginRequest, RegisterRequest, UserOut


class SupabaseExchangeRequest(BaseModel):
    access_token: str = Field(..., min_length=10)
    preferred_language: str = Field(default="ta", max_length=10)


class SupabaseClaimRequest(BaseModel):
    access_token: str = Field(..., min_length=10)
    username: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=3, max_length=128)


router = APIRouter(prefix="/api/auth", tags=["auth"])


def _to_user_out(db: Session, user: User) -> UserOut:
    farmer = get_farmer_for_user(db, user)
    buyer = db.query(Buyer).filter(Buyer.user_id == user.id).first() if user.role == "buyer" else None
    transporter = (
        db.query(Transporter).filter(Transporter.user_id == user.id).first() if user.role == "transporter" else None
    )
    return UserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        phone=user.phone,
        role=user.role,
        full_name=user.full_name,
        preferred_language=user.preferred_language,
        is_demo=user.is_demo,
        farmer_id=farmer.id if farmer else None,
        buyer_id=buyer.id if buyer else None,
        transporter_id=transporter.id if transporter else None,
    )


@router.get("/demo-accounts")
def list_demo_accounts(db: Session = Depends(get_db)):
    """List available demo accounts when DEMO_AUTH_ENABLED=true."""
    settings = get_settings()
    if not settings.DEMO_AUTH_ENABLED:
        return {"demo_auth_enabled": False, "farmers": [], "staff": []}

    farmers = db.query(Farmer).filter(Farmer.is_demo == True).order_by(Farmer.id.asc()).all()  # noqa: E712
    staff = (
        db.query(User)
        .filter(User.is_demo == True, User.role.in_(["fpo_staff", "expert", "buyer", "transporter"]))  # noqa: E712
        .order_by(User.id.asc())
        .all()
    )
    return {
        "demo_auth_enabled": True,
        "notice": "Demo role selector is for local evaluation only and is not production authentication.",
        "farmers": [
            {
                "farmer_id": f.id,
                "full_name": f.full_name,
                "tamil_name": f.tamil_name,
                "village": f.village,
                "district": f.district,
                "phone": f.phone,
            }
            for f in farmers
        ],
        "staff": [
            {
                "user_id": u.id,
                "role": u.role,
                "full_name": u.full_name,
                "username": u.username,
            }
            for u in staff
        ],
    }


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    """Register a new farmer user with normalized email and securely hashed password."""
    email = payload.email.strip().lower()
    existing = db.query(User).filter(func.lower(User.email) == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    base = re.sub(r"[^a-z0-9_]", "_", email.split("@")[0])[:40] or "farmer"
    username = base
    if db.query(User).filter(User.username == username).first():
        username = f"{base}_{secrets.token_hex(3)}"

    user = User(
        username=username,
        email=email,
        password_hash=hash_password(payload.password),
        role="farmer",
        full_name=payload.full_name,
        preferred_language=payload.preferred_language or "ta",
        is_active=True,
        is_demo=False,
    )
    try:
        db.add(user)
        db.commit()
        db.refresh(user)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        ) from exc

    token = create_access_token(user_id=user.id, role=user.role, is_demo_session=False)
    return AuthResponse(access_token=token, auth_mode="password_auth", user=_to_user_out(db, user))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    identifier = (payload.email or payload.username or "").strip()
    user = (
        db.query(User)
        .filter(
            (func.lower(User.email) == identifier.lower())
            | (User.username == identifier)
            | (User.phone == identifier)
        )
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive")

    token = create_access_token(user_id=user.id, role=user.role, is_demo_session=False)
    return AuthResponse(access_token=token, auth_mode="password_auth", user=_to_user_out(db, user))


@router.post("/demo-login", response_model=AuthResponse)
def demo_login(payload: DemoLoginRequest, db: Session = Depends(get_db)):
    """Explicitly labelled demo role selector for local evaluation."""
    settings = get_settings()
    if not settings.DEMO_AUTH_ENABLED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo role login is disabled in this environment",
        )

    if payload.role == "farmer":
        farmer = (
            db.query(Farmer).filter(Farmer.id == payload.farmer_id, Farmer.is_demo == True).first()  # noqa: E712
            if payload.farmer_id
            else db.query(Farmer).filter(Farmer.is_demo == True).order_by(Farmer.id.asc()).first()  # noqa: E712
        )
        if not farmer or not farmer.user_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demo farmer user not found")
        user = (
            db.query(User)
            .filter(User.id == farmer.user_id, User.is_demo == True, User.is_active == True)  # noqa: E712
            .first()
        )
    else:
        user = (
            db.query(User)
            .filter(User.role == payload.role, User.is_demo == True, User.is_active == True)  # noqa: E712
            .first()
        )

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No demo user for role '{payload.role}'")

    token = create_access_token(user_id=user.id, role=user.role, is_demo_session=True)
    return AuthResponse(access_token=token, auth_mode="demo_role_selector", user=_to_user_out(db, user))


@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
):
    if credentials and credentials.credentials:
        revoke_token(credentials.credentials)
    return {"status": "logged_out", "user_id": current_user.id}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _to_user_out(db, current_user)


@router.get("/supabase/config")
def get_supabase_public_config():
    """Return non-secret Supabase Auth configuration for frontend bootstrap."""
    settings = get_settings()
    publishable_key = settings.SUPABASE_PUBLISHABLE_KEY.strip()
    return {
        "supabase_configured": settings.is_supabase_configured,
        "supabase_auth_enabled": settings.SUPABASE_AUTH_ENABLED,
        "supabase_url": settings.SUPABASE_URL.strip(),
        "supabase_publishable_key": publishable_key,
        "publishable_key_configured": bool(publishable_key),
    }


@router.post("/supabase/exchange", response_model=AuthResponse)
async def exchange_supabase_session(payload: SupabaseExchangeRequest, db: Session = Depends(get_db)):
    """Verify a Supabase Auth access token and issue an UZHAVAN360 session token."""
    settings = get_settings()
    if not settings.is_supabase_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase integration is not configured on this server",
        )

    try:
        claims = await verify_supabase_access_token(payload.access_token, settings=settings)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    # Match strictly by verified Supabase Auth UID; never auto-link by email or phone
    user = db.query(User).filter(User.supabase_uid == claims.supabase_uid).first()

    if user:
        if not user.is_active:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive")
    else:
        # Reject implicit email/phone takeover with a non-disclosing 409 Conflict
        if (claims.email and db.query(User).filter(User.email == claims.email).first()) or (
            claims.phone and db.query(User).filter(User.phone == claims.phone).first()
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Account linking conflict. Please sign in or claim your existing account.",
            )
        base_username = (claims.email or claims.phone or f"sb_{claims.supabase_uid[:8]}").split("@")[0]
        username = f"{base_username}_{claims.supabase_uid[:6]}"
        user = User(
            supabase_uid=claims.supabase_uid,
            username=username,
            email=claims.email,
            phone=claims.phone,
            password_hash=hash_password(secrets.token_urlsafe(32)),
            role=claims.role,
            full_name=claims.full_name,
            preferred_language=payload.preferred_language or "ta",
            is_active=True,
            is_demo=False,
        )
        try:
            db.add(user)
            db.flush()
            if claims.role == "farmer":
                user_meta = claims.raw_user.get("user_metadata") or {}
                village = str(user_meta["village"]).strip() if user_meta.get("village") else None
                district = str(user_meta["district"]).strip() if user_meta.get("district") else None
                # Only create Farmer profile when explicit profile fields are provided; never fabricate defaults
                if claims.phone and village and district:
                    farmer = Farmer(
                        user_id=user.id,
                        full_name=claims.full_name,
                        phone=claims.phone,
                        village=village,
                        district=district,
                        preferred_language=payload.preferred_language or "ta",
                        is_demo=False,
                    )
                    FarmerRepository(db).create(farmer, commit=False, record_sync=False)
            db.commit()
            db.refresh(user)
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Account linking conflict. Please sign in or claim your existing account.",
            ) from exc

    token = create_access_token(user_id=user.id, role=user.role, is_demo_session=False)
    return AuthResponse(access_token=token, auth_mode="supabase_auth", user=_to_user_out(db, user))


@router.post("/supabase/claim", response_model=AuthResponse)
async def claim_existing_account(payload: SupabaseClaimRequest, db: Session = Depends(get_db)):
    """Explicitly link an existing UZHAVAN360 account to a Supabase Auth UID after verifying both credentials."""
    settings = get_settings()
    if not settings.is_supabase_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase integration is not configured on this server",
        )

    try:
        claims = await verify_supabase_access_token(payload.access_token, settings=settings)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    already_linked = db.query(User).filter(User.supabase_uid == claims.supabase_uid).first()
    user_query = db.query(User).filter((User.username == payload.username) | (User.phone == payload.username))
    if db.bind is not None and db.bind.dialect.name == "postgresql":
        user_query = user_query.with_for_update()
    user = user_query.first()

    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive")
    if already_linked and already_linked.id != user.id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Account linking conflict. This identity is already linked.",
        )
    if user.supabase_uid:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Account is already claimed.",
        )

    try:
        user.supabase_uid = claims.supabase_uid
        db.add(user)
        db.commit()
        db.refresh(user)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Account linking conflict. This identity is already linked.",
        ) from exc

    token = create_access_token(user_id=user.id, role=user.role, is_demo_session=False)
    return AuthResponse(access_token=token, auth_mode="supabase_auth", user=_to_user_out(db, user))
