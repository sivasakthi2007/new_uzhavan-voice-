"""Authentication endpoints with clean boundary between real password auth and demo role access."""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    bearer_scheme,
    create_access_token,
    get_current_user,
    get_farmer_for_user,
    revoke_token,
    verify_password,
)
from app.database.session import get_db
from app.models.entities import Buyer, Farmer, Transporter, User
from app.schemas.domain import AuthResponse, DemoLoginRequest, LoginRequest, UserOut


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


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .filter((User.username == payload.username) | (User.phone == payload.username))
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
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
            db.query(Farmer).filter(Farmer.id == payload.farmer_id).first()
            if payload.farmer_id
            else db.query(Farmer).order_by(Farmer.id.asc()).first()
        )
        if not farmer or not farmer.user_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demo farmer user not found")
        user = db.query(User).filter(User.id == farmer.user_id).first()
    else:
        user = db.query(User).filter(User.role == payload.role, User.is_active == True).first()  # noqa: E712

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
