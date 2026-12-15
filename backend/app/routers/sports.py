"""Sports Movement Analysis routers: /sports, /sports/analysis, /sports/progress, /sports/reviews."""
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from app.auth.dependencies import (
    ROLE_ADMIN,
    ROLE_SPORTS_PHYSIO,
    ROLE_SPORTS_USER,
    get_current_user,
    require_roles,
)
from app.database.session import get_db
from app.models.sports import (
    SportsGoal,
    SportsMetric,
    SportsObservation,
    SportsReview,
    SportsSession,
    SportsSessionShare,
)
from app.models.user import User
from app.schemas.sports import (
    PhysioReviewCreateRequest,
    ShareSessionRequest,
    SportsAnalysisSubmit,
    SportsGoalCreate,
    SportsGoalOut,
    SportsGoalUpdate,
    SportsMetricOut,
    SportsObservationOut,
    SportsReviewOut,
    SportsSessionOut,
    SportsSessionShareOut,
)
from app.security.audit import log_audit_event
from app.services.media import delete_private_video, resolve_private_video, save_private_video
from app.services.notifications import create_notification
from app.sports.analyzer import analyze_sports_movement
from app.sports.library import get_exercise, list_exercises

sports_router = APIRouter(prefix="/sports", tags=["Sports"])
sports_analysis_router = APIRouter(prefix="/sports/analysis", tags=["Sports Analysis"])
sports_progress_router = APIRouter(prefix="/sports/progress", tags=["Sports Progress"])
sports_reviews_router = APIRouter(prefix="/sports/reviews", tags=["Sports Reviews"])


def _serialize_session(s: SportsSession, db: Session) -> SportsSessionOut:
    owner = db.query(User).options(joinedload(User.profile)).filter(User.id == s.user_id).first()
    shares_out: List[SportsSessionShareOut] = []
    for sh in s.shares:
        physio = db.query(User).options(joinedload(User.profile)).filter(User.id == sh.physio_user_id).first()
        shares_out.append(
            SportsSessionShareOut(
                id=sh.id,
                session_id=sh.session_id,
                physio_user_id=sh.physio_user_id,
                physio_name=physio.profile.full_name if (physio and physio.profile) else None,
                physio_email=physio.email if physio else None,
                explicit_permission=sh.explicit_permission,
                user_note=sh.user_note,
                is_revoked=sh.is_revoked,
                shared_at=sh.shared_at,
            )
        )

    reviews_out: List[SportsReviewOut] = []
    for r in sorted(s.reviews, key=lambda x: x.created_at, reverse=True):
        physio = db.query(User).options(joinedload(User.profile)).filter(User.id == r.physio_user_id).first()
        reviews_out.append(
            SportsReviewOut(
                id=r.id,
                session_id=r.session_id,
                physio_user_id=r.physio_user_id,
                physio_name=physio.profile.full_name if (physio and physio.profile) else None,
                review_status=r.review_status,
                professional_notes=r.professional_notes,
                user_feedback=r.user_feedback,
                recommended_cues=r.recommended_cues or [],
                created_at=r.created_at,
                updated_at=r.updated_at,
            )
        )

    return SportsSessionOut(
        id=s.id,
        user_id=s.user_id,
        owner_name=owner.profile.full_name if (owner and owner.profile) else None,
        exercise_slug=s.exercise_slug,
        camera_view=s.camera_view,
        status=s.status,
        quality_score=s.quality_score,
        quality_label=s.quality_label,
        rejection_reason=s.rejection_reason,
        rep_count=s.rep_count,
        rep_counting_reliable=s.rep_counting_reliable,
        duration_seconds=s.duration_seconds,
        frames_analyzed=s.frames_analyzed,
        valid_pose_frames=s.valid_pose_frames,
        summary_text=s.summary_text,
        correction_cues=s.correction_cues or [],
        key_frames=s.key_frames or [],
        quality_details=s.quality_details or {},
        video_retained=s.video_retained,
        is_synthetic=s.is_synthetic,
        created_at=s.created_at,
        metrics=[
            SportsMetricOut(
                id=m.id,
                metric_key=m.metric_key,
                label=m.label,
                value=m.value,
                unit=m.unit,
                confidence=m.confidence,
                is_measurable=m.is_measurable,
                interpretation=m.interpretation,
                reference_note=m.reference_note,
            )
            for m in s.metrics
        ],
        observations=[
            SportsObservationOut(
                id=o.id,
                category=o.category,
                severity=o.severity,
                finding=o.finding,
                measured_evidence=o.measured_evidence,
                explanation=o.explanation,
                correction_cue=o.correction_cue,
                confidence=o.confidence,
                recommend_physio_review=o.recommend_physio_review,
            )
            for o in s.observations
        ],
        shares=shares_out,
        reviews=reviews_out,
    )


def _load_session_authorized(session_id: int, current_user: User, db: Session) -> SportsSession:
    session = (
        db.query(SportsSession)
        .options(
            joinedload(SportsSession.metrics),
            joinedload(SportsSession.observations),
            joinedload(SportsSession.shares),
            joinedload(SportsSession.reviews),
        )
        .filter(SportsSession.id == session_id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sports session not found.")

    role = current_user.role.name if current_user.role else ""
    if role == ROLE_ADMIN or session.user_id == current_user.id:
        return session

    if role == ROLE_SPORTS_PHYSIO:
        active_share = next(
            (
                sh
                for sh in session.shares
                if sh.physio_user_id == current_user.id and sh.explicit_permission and not sh.is_revoked
            ),
            None,
        )
        if active_share:
            return session

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have permission to access this sports session.",
    )


# ---- /sports endpoints ----
@sports_router.get("/exercises")
def get_exercises():
    return list_exercises()


@sports_router.get("/exercises/{slug}")
def get_exercise_detail(slug: str):
    ex = get_exercise(slug)
    if not ex:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exercise not found.")
    return ex


@sports_router.get("/sessions", response_model=List[SportsSessionOut])
def list_my_sessions(
    exercise_slug: Optional[str] = Query(default=None),
    current_user: User = Depends(require_roles(ROLE_SPORTS_USER, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    q = (
        db.query(SportsSession)
        .options(
            joinedload(SportsSession.metrics),
            joinedload(SportsSession.observations),
            joinedload(SportsSession.shares),
            joinedload(SportsSession.reviews),
        )
        .filter(SportsSession.user_id == current_user.id)
    )
    if exercise_slug in ("squat", "lunge", "pushup"):
        q = q.filter(SportsSession.exercise_slug == exercise_slug)
    sessions = q.order_by(SportsSession.created_at.desc()).limit(100).all()
    return [_serialize_session(s, db) for s in sessions]


@sports_router.get("/sessions/{session_id}", response_model=SportsSessionOut)
def get_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = _load_session_authorized(session_id, current_user, db)
    return _serialize_session(session, db)


@sports_router.delete("/sessions/{session_id}")
def delete_session(
    session_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = db.query(SportsSession).filter(SportsSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sports session not found.")
    if session.user_id != current_user.id and current_user.role.name != ROLE_ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to delete this session.")
    delete_private_video(session.video_path)
    db.delete(session)
    db.commit()
    log_audit_event(
        db=db,
        action="sports_session_deleted",
        resource_type="sports_session",
        resource_id=str(session_id),
        module="sports",
        actor=current_user,
        request=request,
    )
    return {"message": "Sports session deleted."}


@sports_router.post("/sessions/{session_id}/video")
def upload_session_video(
    session_id: int,
    explicit_retain: bool = Query(default=False),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = db.query(SportsSession).filter(SportsSession.id == session_id).first()
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to attach video.")
    allow_retain = explicit_retain or (current_user.profile and current_user.profile.allow_video_retention)
    if not allow_retain:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Video retention is disabled. Enable explicit video retention to store recordings.",
        )
    key = save_private_video(file, "sports", current_user.id)
    session.video_retained = True
    session.video_path = key
    db.commit()
    return {"message": "Video saved privately.", "video_retained": True}


@sports_router.get("/sessions/{session_id}/video")
def stream_session_video(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = _load_session_authorized(session_id, current_user, db)
    if not session.video_retained or not session.video_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No retained video for this session.")
    path = resolve_private_video(session.video_path)
    if not path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video file not found.")
    return FileResponse(path)


@sports_router.post("/sessions/{session_id}/share", response_model=SportsSessionShareOut)
def share_session_with_physio(
    session_id: int,
    payload: ShareSessionRequest,
    request: Request,
    current_user: User = Depends(require_roles(ROLE_SPORTS_USER, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    if not payload.explicit_permission:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit user permission is required before sharing a sports session.",
        )

    session = db.query(SportsSession).filter(SportsSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    if session.user_id != current_user.id and current_user.role.name != ROLE_ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only session owner can share.")

    physio = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.profile))
        .filter(User.id == payload.physio_user_id)
        .first()
    )
    if not physio or not physio.role or physio.role.name != ROLE_SPORTS_PHYSIO:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Target user is not a Sports Physiotherapist.")

    share = (
        db.query(SportsSessionShare)
        .filter(
            SportsSessionShare.session_id == session_id,
            SportsSessionShare.physio_user_id == physio.id,
        )
        .first()
    )
    if share:
        share.explicit_permission = True
        share.is_revoked = False
        share.revoked_at = None
        share.user_note = payload.user_note
        share.shared_at = datetime.now(timezone.utc)
    else:
        share = SportsSessionShare(
            session_id=session_id,
            owner_user_id=current_user.id,
            physio_user_id=physio.id,
            explicit_permission=True,
            user_note=payload.user_note,
            is_revoked=False,
        )
        db.add(share)
    db.commit()
    db.refresh(share)

    create_notification(
        db=db,
        user_id=physio.id,
        module="sports",
        category="session_shared",
        title="New Sports Session Shared for Review",
        message=f"{current_user.profile.full_name if current_user.profile else current_user.email} shared a {session.exercise_slug} assessment.",
        link=f"/sports/physio/review/{session.id}",
    )
    log_audit_event(
        db=db,
        action="sports_session_shared",
        resource_type="sports_session",
        resource_id=str(session_id),
        module="sports",
        actor=current_user,
        details={"physio_user_id": physio.id},
        request=request,
    )

    return SportsSessionShareOut(
        id=share.id,
        session_id=share.session_id,
        physio_user_id=share.physio_user_id,
        physio_name=physio.profile.full_name if physio.profile else physio.email,
        physio_email=physio.email,
        explicit_permission=share.explicit_permission,
        user_note=share.user_note,
        is_revoked=share.is_revoked,
        shared_at=share.shared_at,
    )


@sports_router.delete("/sessions/{session_id}/share/{physio_user_id}")
def revoke_session_share(
    session_id: int,
    physio_user_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = db.query(SportsSession).filter(SportsSession.id == session_id).first()
    if not session or (session.user_id != current_user.id and current_user.role.name != ROLE_ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")
    share = (
        db.query(SportsSessionShare)
        .filter(
            SportsSessionShare.session_id == session_id,
            SportsSessionShare.physio_user_id == physio_user_id,
        )
        .first()
    )
    if not share:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Share record not found.")
    share.is_revoked = True
    share.revoked_at = datetime.now(timezone.utc)
    db.commit()
    log_audit_event(
        db=db,
        action="sports_session_share_revoked",
        resource_type="sports_session",
        resource_id=str(session_id),
        module="sports",
        actor=current_user,
        details={"physio_user_id": physio_user_id},
        request=request,
    )
    return {"message": "Session sharing revoked."}


@sports_router.get("/goals", response_model=List[SportsGoalOut])
def list_goals(
    current_user: User = Depends(require_roles(ROLE_SPORTS_USER, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    return (
        db.query(SportsGoal)
        .filter(SportsGoal.user_id == current_user.id)
        .order_by(SportsGoal.created_at.desc())
        .all()
    )


@sports_router.post("/goals", response_model=SportsGoalOut, status_code=status.HTTP_201_CREATED)
def create_goal(
    payload: SportsGoalCreate,
    current_user: User = Depends(require_roles(ROLE_SPORTS_USER, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    goal = SportsGoal(
        user_id=current_user.id,
        exercise_slug=payload.exercise_slug,
        title=payload.title.strip(),
        target_metric_key=payload.target_metric_key,
        target_description=payload.target_description.strip(),
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal


@sports_router.patch("/goals/{goal_id}", response_model=SportsGoalOut)
def update_goal(
    goal_id: int,
    payload: SportsGoalUpdate,
    current_user: User = Depends(require_roles(ROLE_SPORTS_USER, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    goal = db.query(SportsGoal).filter(SportsGoal.id == goal_id, SportsGoal.user_id == current_user.id).first()
    if not goal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found.")
    goal.status = payload.status
    db.commit()
    db.refresh(goal)
    return goal


# ---- /sports/analysis endpoints ----
@sports_analysis_router.post("/submit", response_model=SportsSessionOut, status_code=status.HTTP_201_CREATED)
def submit_sports_analysis(
    payload: SportsAnalysisSubmit,
    request: Request,
    current_user: User = Depends(require_roles(ROLE_SPORTS_USER, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    frames_raw = [
        {"t": f.t, "landmarks": [lm.model_dump() for lm in f.landmarks]}
        for f in payload.frames
    ]
    result = analyze_sports_movement(
        exercise_slug=payload.exercise_slug,
        camera_view=payload.camera_view,
        frames=frames_raw,
        duration_seconds=payload.duration_seconds,
        lighting_score=payload.lighting_score,
    )

    session = SportsSession(
        user_id=current_user.id,
        exercise_slug=payload.exercise_slug,
        camera_view=payload.camera_view,
        status=result["status"],
        quality_score=result["quality_score"],
        quality_label=result["quality_label"],
        rejection_reason=result["rejection_reason"],
        rep_count=result["rep_count"],
        rep_counting_reliable=result["rep_counting_reliable"],
        duration_seconds=payload.duration_seconds,
        frames_analyzed=result["frames_analyzed"],
        valid_pose_frames=result["valid_pose_frames"],
        summary_text=result["summary_text"],
        correction_cues=result["correction_cues"],
        key_frames=result["key_frames"],
        quality_details=result["quality_details"],
        video_retained=False,
        is_synthetic=False,
    )
    db.add(session)
    db.flush()

    for m in result["metrics"]:
        db.add(SportsMetric(session_id=session.id, **m))
    for o in result["observations"]:
        db.add(SportsObservation(session_id=session.id, **o))

    db.commit()

    create_notification(
        db=db,
        user_id=current_user.id,
        module="sports",
        category="assessment_completed",
        title=f"{payload.exercise_slug.capitalize()} Assessment {'Completed' if result['status'] == 'completed' else 'Needs Retake'}",
        message=result["summary_text"][:220],
        link=f"/sports/sessions/{session.id}",
    )

    log_audit_event(
        db=db,
        action="sports_analysis_submitted",
        resource_type="sports_session",
        resource_id=str(session.id),
        module="sports",
        actor=current_user,
        details={"exercise": payload.exercise_slug, "status": result["status"], "quality": result["quality_score"]},
        request=request,
    )

    loaded = _load_session_authorized(session.id, current_user, db)
    return _serialize_session(loaded, db)


# ---- /sports/progress endpoints ----
@sports_progress_router.get("/summary")
def get_sports_progress_summary(
    exercise_slug: Optional[str] = Query(default=None),
    current_user: User = Depends(require_roles(ROLE_SPORTS_USER, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    q = (
        db.query(SportsSession)
        .options(joinedload(SportsSession.metrics), joinedload(SportsSession.observations))
        .filter(SportsSession.user_id == current_user.id)
    )
    if exercise_slug in ("squat", "lunge", "pushup"):
        q = q.filter(SportsSession.exercise_slug == exercise_slug)

    sessions = q.order_by(SportsSession.created_at.asc()).all()
    completed = [s for s in sessions if s.status == "completed"]

    # Repeated observation counts
    obs_counts: Dict[str, int] = {}
    for s in completed:
        for o in s.observations:
            if o.severity in ("watch", "attention"):
                key = f"{s.exercise_slug}: {o.finding}"
                obs_counts[key] = obs_counts.get(key, 0) + 1

    # Exercise-specific metric series (only compatible exercises compared)
    series_by_exercise: Dict[str, List[Dict[str, Any]]] = {"squat": [], "lunge": [], "pushup": []}
    for s in completed:
        point: Dict[str, Any] = {
            "session_id": s.id,
            "date": s.created_at.strftime("%Y-%m-%d"),
            "quality_score": s.quality_score,
            "rep_count": s.rep_count,
            "is_synthetic": s.is_synthetic,
        }
        for m in s.metrics:
            if m.is_measurable and m.value is not None:
                point[m.metric_key] = m.value
        series_by_exercise.setdefault(s.exercise_slug, []).append(point)

    # Previous vs current comparison for each exercise with >=2 completed sessions
    comparisons: Dict[str, Any] = {}
    for slug, pts in series_by_exercise.items():
        if len(pts) >= 2:
            prev_s = [s for s in completed if s.exercise_slug == slug][-2]
            curr_s = [s for s in completed if s.exercise_slug == slug][-1]
            prev_map = {m.metric_key: m for m in prev_s.metrics if m.is_measurable and m.value is not None}
            deltas = []
            for m in curr_s.metrics:
                if m.is_measurable and m.value is not None and m.metric_key in prev_map:
                    prev_val = prev_map[m.metric_key].value
                    deltas.append({
                        "metric_key": m.metric_key,
                        "label": m.label,
                        "unit": m.unit,
                        "previous": prev_val,
                        "current": m.value,
                        "delta": round(m.value - prev_val, 2),
                    })
            comparisons[slug] = {
                "previous_session_id": prev_s.id,
                "current_session_id": curr_s.id,
                "previous_date": prev_s.created_at.isoformat(),
                "current_date": curr_s.created_at.isoformat(),
                "metric_deltas": deltas,
            }

    return {
        "total_sessions": len(sessions),
        "completed_sessions": len(completed),
        "rejected_sessions": len([s for s in sessions if s.status == "rejected_low_quality"]),
        "repeated_observations": [
            {"label": k, "count": v}
            for k, v in sorted(obs_counts.items(), key=lambda item: -item[1])
        ],
        "series_by_exercise": series_by_exercise,
        "previous_vs_current": comparisons,
    }


# ---- /sports/reviews endpoints (Physiotherapist Portal) ----
@sports_reviews_router.get("/shared-sessions", response_model=List[SportsSessionOut])
def list_shared_sessions_for_physio(
    current_user: User = Depends(require_roles(ROLE_SPORTS_PHYSIO, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    if current_user.role.name == ROLE_ADMIN:
        sessions = (
            db.query(SportsSession)
            .options(
                joinedload(SportsSession.metrics),
                joinedload(SportsSession.observations),
                joinedload(SportsSession.shares),
                joinedload(SportsSession.reviews),
            )
            .join(SportsSessionShare)
            .filter(SportsSessionShare.is_revoked == False)  # noqa: E712
            .order_by(SportsSession.created_at.desc())
            .all()
        )
    else:
        sessions = (
            db.query(SportsSession)
            .options(
                joinedload(SportsSession.metrics),
                joinedload(SportsSession.observations),
                joinedload(SportsSession.shares),
                joinedload(SportsSession.reviews),
            )
            .join(SportsSessionShare)
            .filter(
                SportsSessionShare.physio_user_id == current_user.id,
                SportsSessionShare.explicit_permission == True,  # noqa: E712
                SportsSessionShare.is_revoked == False,  # noqa: E712
            )
            .order_by(SportsSession.created_at.desc())
            .all()
        )
    return [_serialize_session(s, db) for s in sessions]


@sports_reviews_router.post("/{session_id}", response_model=SportsReviewOut, status_code=status.HTTP_201_CREATED)
def submit_physio_review(
    session_id: int,
    payload: PhysioReviewCreateRequest,
    request: Request,
    current_user: User = Depends(require_roles(ROLE_SPORTS_PHYSIO, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    session = _load_session_authorized(session_id, current_user, db)

    review = SportsReview(
        session_id=session.id,
        physio_user_id=current_user.id,
        review_status=payload.review_status,
        professional_notes=payload.professional_notes.strip(),
        user_feedback=payload.user_feedback.strip(),
        recommended_cues=[c.strip() for c in payload.recommended_cues if c.strip()],
    )
    db.add(review)
    db.commit()
    db.refresh(review)

    create_notification(
        db=db,
        user_id=session.user_id,
        module="sports",
        category="physio_feedback",
        title="New Physiotherapist Feedback",
        message=f"Your {session.exercise_slug} session received a review ({payload.review_status}).",
        link=f"/sports/sessions/{session.id}",
    )

    log_audit_event(
        db=db,
        action="sports_physio_review_submitted",
        resource_type="sports_review",
        resource_id=str(review.id),
        module="sports",
        actor=current_user,
        details={"session_id": session.id, "status": payload.review_status},
        request=request,
    )

    return SportsReviewOut(
        id=review.id,
        session_id=review.session_id,
        physio_user_id=review.physio_user_id,
        physio_name=current_user.profile.full_name if current_user.profile else current_user.email,
        review_status=review.review_status,
        professional_notes=review.professional_notes,
        user_feedback=review.user_feedback,
        recommended_cues=review.recommended_cues or [],
        created_at=review.created_at,
        updated_at=review.updated_at,
    )
