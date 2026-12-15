"""Authentication router: register, login, logout, onboarding, password change, account deletion."""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload

from app.auth.dependencies import get_current_user
from app.config import settings
from app.database.session import get_db
from app.models.user import Role, User, UserProfile
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    LoginRequest,
    OnboardingRequest,
    RegisterRequest,
    UserSummary,
)
from app.security.audit import log_audit_event
from app.security.jwt import create_access_token
from app.security.password import hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _to_user_summary(user: User) -> UserSummary:
    profile = user.profile
    return UserSummary(
        id=user.id,
        email=user.email,
        role=user.role.name if user.role else "sports_user",
        role_display=user.role.display_name if user.role else "Sports User",
        full_name=profile.full_name if profile else user.email.split("@")[0],
        is_demo=user.is_demo,
        onboarding_completed=user.onboarding_completed,
        preferred_module=profile.preferred_module if profile else "auto",
        allow_local_analytics=profile.allow_local_analytics if profile else True,
        allow_video_retention=profile.allow_video_retention if profile else False,
        organization=profile.organization if profile else None,
        credentials=profile.credentials if profile else None,
        created_at=user.created_at,
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    email_norm = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == email_norm).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    role_obj = db.query(Role).filter(Role.name == payload.role).first()
    if not role_obj:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selected role is not configured.",
        )

    preferred_mod = "infant" if payload.role in ("parent", "infant_clinician") else "sports"

    user = User(
        email=email_norm,
        password_hash=hash_password(payload.password),
        role_id=role_obj.id,
        is_active=True,
        is_demo=False,
        onboarding_completed=False,
    )
    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        full_name=payload.full_name.strip(),
        organization=payload.organization.strip() if payload.organization else None,
        credentials=payload.credentials.strip() if payload.credentials else None,
        preferred_module=preferred_mod,
        allow_local_analytics=True,
        allow_video_retention=False,
    )
    db.add(profile)
    db.commit()

    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.profile))
        .filter(User.id == user.id)
        .first()
    )

    log_audit_event(
        db=db,
        action="user_registered",
        resource_type="user",
        resource_id=str(user.id),
        module="shared",
        actor=user,
        details={"role": role_obj.name},
        request=request,
    )

    token = create_access_token(
        subject=str(user.id),
        role=role_obj.name,
        extra_claims={"tv": user.token_version},
    )
    return AuthResponse(
        access_token=token,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user=_to_user_summary(user),
    )


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email_norm = payload.email.strip().lower()
    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.profile))
        .filter(User.email == email_norm)
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        log_audit_event(
            db=db,
            action="login_failed",
            resource_type="user",
            resource_id=email_norm,
            module="shared",
            details={"reason": "invalid_credentials"},
            request=request,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated.",
        )

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()

    log_audit_event(
        db=db,
        action="login_succeeded",
        resource_type="user",
        resource_id=str(user.id),
        module="shared",
        actor=user,
        request=request,
    )

    token = create_access_token(
        subject=str(user.id),
        role=user.role.name,
        extra_claims={"tv": user.token_version},
    )
    return AuthResponse(
        access_token=token,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user=_to_user_summary(user),
    )


@router.post("/logout")
def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.token_version += 1
    db.commit()
    log_audit_event(
        db=db,
        action="logout",
        resource_type="user",
        resource_id=str(current_user.id),
        module="shared",
        actor=current_user,
        request=request,
    )
    return {"message": "Signed out successfully and session token invalidated."}


@router.get("/me", response_model=UserSummary)
def get_me(current_user: User = Depends(get_current_user)):
    return _to_user_summary(current_user)


@router.post("/onboarding", response_model=UserSummary)
def complete_onboarding(
    payload: OnboardingRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.role and current_user.role.name != "admin":
        new_role = db.query(Role).filter(Role.name == payload.role).first()
        if new_role:
            current_user.role_id = new_role.id

    profile = current_user.profile
    if profile:
        profile.preferred_module = payload.preferred_module
        if payload.organization is not None:
            profile.organization = payload.organization.strip() or None
        if payload.credentials is not None:
            profile.credentials = payload.credentials.strip() or None
        if payload.bio is not None:
            profile.bio = payload.bio.strip() or None

    current_user.onboarding_completed = True
    db.commit()

    refreshed = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.profile))
        .filter(User.id == current_user.id)
        .first()
    )
    log_audit_event(
        db=db,
        action="onboarding_completed",
        resource_type="user",
        resource_id=str(current_user.id),
        module="shared",
        actor=refreshed,
        request=request,
    )
    return _to_user_summary(refreshed)


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    current_user.password_hash = hash_password(payload.new_password)
    current_user.token_version += 1
    db.commit()

    log_audit_event(
        db=db,
        action="password_changed",
        resource_type="user",
        resource_id=str(current_user.id),
        module="shared",
        actor=current_user,
        request=request,
    )
    token = create_access_token(
        subject=str(current_user.id),
        role=current_user.role.name,
        extra_claims={"tv": current_user.token_version},
    )
    return {"message": "Password updated successfully.", "access_token": token}


@router.delete("/account")
def delete_account(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = current_user.id
    email = current_user.email
    log_audit_event(
        db=db,
        action="account_deleted",
        resource_type="user",
        resource_id=str(user_id),
        module="shared",
        actor=current_user,
        details={"email": email},
        request=request,
    )
    db.delete(current_user)
    db.commit()
    return {"message": "Account and associated personal records permanently deleted."}
