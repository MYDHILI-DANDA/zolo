"""Users router: profile management, specialist lookup, and admin directory."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload

from app.auth.dependencies import (
    ROLE_ADMIN,
    ROLE_INFANT_CLINICIAN,
    ROLE_SPORTS_PHYSIO,
    get_current_user,
    require_roles,
)
from app.database.session import get_db
from app.models.user import User
from app.schemas.users import ProfileUpdateRequest, SpecialistLookupItem, UserProfileResponse
from app.security.audit import log_audit_event

router = APIRouter(prefix="/users", tags=["Users"])


def _to_profile_response(user: User) -> UserProfileResponse:
    p = user.profile
    return UserProfileResponse(
        id=user.id,
        email=user.email,
        role=user.role.name,
        role_display=user.role.display_name,
        full_name=p.full_name if p else user.email,
        phone=p.phone if p else None,
        organization=p.organization if p else None,
        credentials=p.credentials if p else None,
        bio=p.bio if p else None,
        preferred_module=p.preferred_module if p else "auto",
        allow_local_analytics=p.allow_local_analytics if p else True,
        allow_video_retention=p.allow_video_retention if p else False,
        is_demo=user.is_demo,
        onboarding_completed=user.onboarding_completed,
        created_at=user.created_at,
    )


@router.get("/profile", response_model=UserProfileResponse)
def get_profile(current_user: User = Depends(get_current_user)):
    return _to_profile_response(current_user)


@router.put("/profile", response_model=UserProfileResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = current_user.profile
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")

    if payload.full_name is not None:
        profile.full_name = payload.full_name.strip()
    if payload.phone is not None:
        profile.phone = payload.phone.strip() or None
    if payload.organization is not None:
        profile.organization = payload.organization.strip() or None
    if payload.credentials is not None:
        profile.credentials = payload.credentials.strip() or None
    if payload.bio is not None:
        profile.bio = payload.bio.strip() or None
    if payload.preferred_module is not None and payload.preferred_module in ("auto", "sports", "infant"):
        profile.preferred_module = payload.preferred_module

    db.commit()
    db.refresh(profile)
    log_audit_event(
        db=db,
        action="profile_updated",
        resource_type="user_profile",
        resource_id=str(current_user.id),
        module="shared",
        actor=current_user,
        request=request,
    )
    return _to_profile_response(current_user)


@router.get("/specialists/physios", response_model=List[SpecialistLookupItem])
def list_sports_physios(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List verified sports physiotherapists available for explicit session sharing."""
    users = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.profile))
        .filter(User.is_active == True)  # noqa: E712
        .all()
    )
    return [
        SpecialistLookupItem(
            id=u.id,
            email=u.email,
            full_name=u.profile.full_name if u.profile else u.email,
            role=u.role.name,
            organization=u.profile.organization if u.profile else None,
            credentials=u.profile.credentials if u.profile else None,
        )
        for u in users
        if u.role and u.role.name == ROLE_SPORTS_PHYSIO
    ]


@router.get("/specialists/infant-clinicians", response_model=List[SpecialistLookupItem])
def list_infant_clinicians(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List infant clinicians available for explicit parent authorization."""
    users = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.profile))
        .filter(User.is_active == True)  # noqa: E712
        .all()
    )
    return [
        SpecialistLookupItem(
            id=u.id,
            email=u.email,
            full_name=u.profile.full_name if u.profile else u.email,
            role=u.role.name,
            organization=u.profile.organization if u.profile else None,
            credentials=u.profile.credentials if u.profile else None,
        )
        for u in users
        if u.role and u.role.name == ROLE_INFANT_CLINICIAN
    ]


@router.get("/admin/list", response_model=List[UserProfileResponse])
def admin_list_users(
    current_user: User = Depends(require_roles(ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    users = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.profile))
        .order_by(User.id.asc())
        .all()
    )
    return [_to_profile_response(u) for u in users]
