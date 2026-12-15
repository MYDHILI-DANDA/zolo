"""Privacy, video deletion, demo reset, and admin audit log router."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.auth.dependencies import ROLE_ADMIN, get_current_user, require_roles
from app.database.session import get_db
from app.models.infant import Infant, InfantMovementSession
from app.models.sports import SportsSession
from app.models.user import AuditLog, User
from app.schemas.privacy import AuditLogOut, PrivacySettingsOut, PrivacySettingsUpdate
from app.security.audit import log_audit_event
from app.services.media import delete_private_video

router = APIRouter(prefix="/privacy", tags=["Privacy & Security"])


@router.get("/settings", response_model=PrivacySettingsOut)
def get_privacy_settings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sports_videos = (
        db.query(SportsSession)
        .filter(SportsSession.user_id == current_user.id, SportsSession.video_retained == True)  # noqa: E712
        .count()
    )
    infant_ids = [i.id for i in db.query(Infant.id).filter(Infant.parent_user_id == current_user.id).all()]
    infant_videos = 0
    if infant_ids:
        infant_videos = (
            db.query(InfantMovementSession)
            .filter(
                InfantMovementSession.infant_id.in_(infant_ids),
                InfantMovementSession.video_retained == True,  # noqa: E712
            )
            .count()
        )
    profile = current_user.profile
    return PrivacySettingsOut(
        allow_local_analytics=profile.allow_local_analytics if profile else True,
        allow_video_retention=profile.allow_video_retention if profile else False,
        retained_sports_videos=sports_videos,
        retained_infant_videos=infant_videos,
    )


@router.put("/settings", response_model=PrivacySettingsOut)
def update_privacy_settings(
    payload: PrivacySettingsUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = current_user.profile
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")
    if payload.allow_local_analytics is not None:
        profile.allow_local_analytics = payload.allow_local_analytics
    if payload.allow_video_retention is not None:
        profile.allow_video_retention = payload.allow_video_retention
    db.commit()

    log_audit_event(
        db=db,
        action="privacy_settings_updated",
        resource_type="user_profile",
        resource_id=str(current_user.id),
        module="shared",
        actor=current_user,
        details={
            "allow_local_analytics": profile.allow_local_analytics,
            "allow_video_retention": profile.allow_video_retention,
        },
        request=request,
    )
    return get_privacy_settings(current_user=current_user, db=db)


@router.delete("/videos")
def delete_all_my_retained_videos(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete all privately retained sports and infant videos owned by the current user."""
    deleted_count = 0
    sports_sessions = (
        db.query(SportsSession)
        .filter(SportsSession.user_id == current_user.id, SportsSession.video_retained == True)  # noqa: E712
        .all()
    )
    for s in sports_sessions:
        if delete_private_video(s.video_path):
            deleted_count += 1
        s.video_retained = False
        s.video_path = None

    infant_ids = [i.id for i in db.query(Infant.id).filter(Infant.parent_user_id == current_user.id).all()]
    if infant_ids:
        infant_sessions = (
            db.query(InfantMovementSession)
            .filter(
                InfantMovementSession.infant_id.in_(infant_ids),
                InfantMovementSession.video_retained == True,  # noqa: E712
            )
            .all()
        )
        for ims in infant_sessions:
            if delete_private_video(ims.video_path):
                deleted_count += 1
            ims.video_retained = False
            ims.video_path = None

    db.commit()
    log_audit_event(
        db=db,
        action="retained_videos_purged",
        resource_type="media",
        resource_id=str(current_user.id),
        module="shared",
        actor=current_user,
        details={"deleted_files": deleted_count},
        request=request,
    )
    return {"message": "All retained videos have been removed.", "deleted_files": deleted_count}


@router.get("/audit-logs", response_model=List[AuditLogOut])
def get_audit_logs(
    current_user: User = Depends(require_roles(ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    return db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(200).all()
