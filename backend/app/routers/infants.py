"""Infant Development Monitoring routers across all required /infants/* prefixes."""
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from app.auth.dependencies import (
    ROLE_ADMIN,
    ROLE_INFANT_CLINICIAN,
    ROLE_PARENT,
    get_current_user,
    require_roles,
)
from app.database.session import get_db
from app.infant.movement_analyzer import analyze_infant_movement
from app.infant.references import REFERENCE_MILESTONES, compute_age_metrics
from app.infant.screening import run_longitudinal_screening
from app.models.infant import (
    Infant,
    InfantClinicalAssessment,
    InfantConsent,
    InfantDevelopmentRecord,
    InfantFollowup,
    InfantGrowthRecord,
    InfantMovementObservation,
    InfantMovementSession,
    InfantReferral,
    InfantScreeningFlag,
    InfantSessionShare,
)
from app.models.user import User
from app.schemas.infant import (
    ClinicalAssessmentCreate,
    ClinicalAssessmentOut,
    ConsentOut,
    ConsentUpdateRequest,
    DevelopmentRecordCreate,
    DevelopmentRecordOut,
    FollowupCreate,
    FollowupOut,
    FollowupStatusUpdate,
    GrowthRecordCreate,
    GrowthRecordOut,
    InfantCreate,
    InfantMovementObservationOut,
    InfantMovementSessionOut,
    InfantMovementSubmit,
    InfantOut,
    InfantShareOut,
    InfantShareRequest,
    InfantUpdate,
    ReferralCreate,
    ReferralOut,
    ReferralStatusUpdate,
    ScreeningFlagOut,
)
from app.security.audit import log_audit_event
from app.services.media import delete_private_video, resolve_private_video, save_private_video
from app.services.notifications import create_notification

infants_router = APIRouter(prefix="/infants", tags=["Infants"])
infants_dev_router = APIRouter(prefix="/infants/development", tags=["Infant Development"])
infants_growth_router = APIRouter(prefix="/infants/growth", tags=["Infant Growth"])
infants_movement_router = APIRouter(prefix="/infants/movement", tags=["Infant Movement"])
infants_screening_router = APIRouter(prefix="/infants/screening", tags=["Infant Screening"])
infants_clinical_router = APIRouter(prefix="/infants/clinical", tags=["Infant Clinical"])
infants_referrals_router = APIRouter(prefix="/infants/referrals", tags=["Infant Referrals"])
infants_followups_router = APIRouter(prefix="/infants/followups", tags=["Infant Followups"])


def _authorize_infant(
    infant_id: int,
    current_user: User,
    db: Session,
    require_parent_owner: bool = False,
) -> Infant:
    infant = db.query(Infant).filter(Infant.id == infant_id).first()
    if not infant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Infant profile not found.")

    role = current_user.role.name if current_user.role else ""
    if role == ROLE_ADMIN:
        return infant

    if infant.parent_user_id == current_user.id and role == ROLE_PARENT:
        return infant

    if not require_parent_owner and role == ROLE_INFANT_CLINICIAN:
        share = (
            db.query(InfantSessionShare)
            .filter(
                InfantSessionShare.infant_id == infant_id,
                InfantSessionShare.clinician_user_id == current_user.id,
                InfantSessionShare.is_revoked == False,  # noqa: E712
            )
            .first()
        )
        if share:
            return infant

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have authorization to access this infant record.",
    )


def _serialize_infant(infant: Infant, db: Session) -> InfantOut:
    parent = db.query(User).options(joinedload(User.profile)).filter(User.id == infant.parent_user_id).first()
    ages = compute_age_metrics(
        dob=infant.date_of_birth,
        gestational_age_weeks=infant.gestational_age_weeks,
        gestational_age_days=infant.gestational_age_days,
    )
    return InfantOut(
        id=infant.id,
        parent_user_id=infant.parent_user_id,
        parent_name=parent.profile.full_name if (parent and parent.profile) else None,
        first_name=infant.first_name,
        date_of_birth=infant.date_of_birth,
        sex=infant.sex,
        gestational_age_weeks=infant.gestational_age_weeks,
        gestational_age_days=infant.gestational_age_days,
        birth_weight_grams=infant.birth_weight_grams,
        birth_history_notes=infant.birth_history_notes,
        chronological_age_months=ages["chronological_age_months"],
        corrected_age_months=ages["corrected_age_months"],
        is_preterm=ages["is_preterm"],
        correction_applied=ages["correction_applied"],
        is_synthetic=infant.is_synthetic,
        created_at=infant.created_at,
    )


def _serialize_movement_session(s: InfantMovementSession) -> InfantMovementSessionOut:
    return InfantMovementSessionOut(
        id=s.id,
        infant_id=s.infant_id,
        consent_verified=s.consent_verified,
        posture_context=s.posture_context,
        duration_seconds=s.duration_seconds,
        frames_analyzed=s.frames_analyzed,
        reliable_frames=s.reliable_frames,
        pose_model_used=s.pose_model_used,
        suitability_status=s.suitability_status,
        quality_score=s.quality_score,
        inconclusive_reason=s.inconclusive_reason,
        visibility_report=s.visibility_report or {},
        measurements_json=s.measurements_json or {},
        summary_text=s.summary_text,
        video_retained=s.video_retained,
        corrected_age_months=s.corrected_age_months,
        is_synthetic=s.is_synthetic,
        created_at=s.created_at,
        observations=[
            InfantMovementObservationOut(
                id=o.id,
                source_type=o.source_type,
                domain=o.domain,
                observation_text=o.observation_text,
                supporting_metrics=o.supporting_metrics or {},
                confidence_note=o.confidence_note,
                limitation_note=o.limitation_note,
            )
            for o in s.observations
        ],
    )


# ---- /infants endpoints ----
@infants_router.get("", response_model=List[InfantOut])
def list_authorized_infants(
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    role = current_user.role.name
    if role == ROLE_ADMIN:
        infants = db.query(Infant).order_by(Infant.created_at.desc()).all()
    elif role == ROLE_PARENT:
        infants = db.query(Infant).filter(Infant.parent_user_id == current_user.id).order_by(Infant.created_at.desc()).all()
    else:
        infants = (
            db.query(Infant)
            .join(InfantSessionShare)
            .filter(
                InfantSessionShare.clinician_user_id == current_user.id,
                InfantSessionShare.is_revoked == False,  # noqa: E712
            )
            .order_by(Infant.created_at.desc())
            .all()
        )
    return [_serialize_infant(i, db) for i in infants]


@infants_router.post("", response_model=InfantOut, status_code=status.HTTP_201_CREATED)
def create_infant_profile(
    payload: InfantCreate,
    request: Request,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    if payload.date_of_birth > date.today():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Date of birth cannot be in the future.")

    infant = Infant(
        parent_user_id=current_user.id,
        first_name=payload.first_name.strip(),
        date_of_birth=payload.date_of_birth,
        sex=payload.sex,
        gestational_age_weeks=payload.gestational_age_weeks,
        gestational_age_days=payload.gestational_age_days or 0,
        birth_weight_grams=payload.birth_weight_grams,
        birth_history_notes=payload.birth_history_notes.strip() if payload.birth_history_notes else None,
        is_synthetic=False,
    )
    db.add(infant)
    db.flush()

    # Initialize explicit default consents (all false by default for privacy safety)
    for ctype in ("camera_recording", "video_retention", "clinician_sharing"):
        db.add(
            InfantConsent(
                infant_id=infant.id,
                parent_user_id=current_user.id,
                consent_type=ctype,
                granted=False,
            )
        )
    db.commit()
    db.refresh(infant)

    log_audit_event(
        db=db,
        action="infant_profile_created",
        resource_type="infant",
        resource_id=str(infant.id),
        module="infant",
        actor=current_user,
        request=request,
    )
    return _serialize_infant(infant, db)


@infants_router.get("/reference-milestones")
def get_reference_milestones():
    return REFERENCE_MILESTONES


@infants_router.get("/{infant_id}", response_model=InfantOut)
def get_infant_profile(
    infant_id: int,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    infant = _authorize_infant(infant_id, current_user, db)
    return _serialize_infant(infant, db)


@infants_router.put("/{infant_id}", response_model=InfantOut)
def update_infant_profile(
    infant_id: int,
    payload: InfantUpdate,
    request: Request,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    infant = _authorize_infant(infant_id, current_user, db, require_parent_owner=(current_user.role.name != ROLE_ADMIN))
    if payload.first_name is not None:
        infant.first_name = payload.first_name.strip()
    if payload.date_of_birth is not None:
        if payload.date_of_birth > date.today():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Date of birth cannot be in the future.")
        infant.date_of_birth = payload.date_of_birth
    if payload.sex is not None:
        infant.sex = payload.sex
    if payload.gestational_age_weeks is not None:
        infant.gestational_age_weeks = payload.gestational_age_weeks
    if payload.gestational_age_days is not None:
        infant.gestational_age_days = payload.gestational_age_days
    if payload.birth_weight_grams is not None:
        infant.birth_weight_grams = payload.birth_weight_grams
    if payload.birth_history_notes is not None:
        infant.birth_history_notes = payload.birth_history_notes.strip() or None

    db.commit()
    db.refresh(infant)
    log_audit_event(
        db=db,
        action="infant_profile_updated",
        resource_type="infant",
        resource_id=str(infant_id),
        module="infant",
        actor=current_user,
        request=request,
    )
    return _serialize_infant(infant, db)


@infants_router.get("/{infant_id}/consents", response_model=List[ConsentOut])
def list_consents(
    infant_id: int,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    _authorize_infant(infant_id, current_user, db)
    return db.query(InfantConsent).filter(InfantConsent.infant_id == infant_id).all()


@infants_router.put("/{infant_id}/consents", response_model=ConsentOut)
def update_consent(
    infant_id: int,
    payload: ConsentUpdateRequest,
    request: Request,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    infant = _authorize_infant(infant_id, current_user, db, require_parent_owner=(current_user.role.name != ROLE_ADMIN))
    consent = (
        db.query(InfantConsent)
        .filter(
            InfantConsent.infant_id == infant.id,
            InfantConsent.consent_type == payload.consent_type,
        )
        .first()
    )
    now = datetime.now(timezone.utc)
    if not consent:
        consent = InfantConsent(
            infant_id=infant.id,
            parent_user_id=infant.parent_user_id,
            consent_type=payload.consent_type,
            granted=payload.granted,
            granted_at=now if payload.granted else None,
            revoked_at=None if payload.granted else now,
        )
        db.add(consent)
    else:
        consent.granted = payload.granted
        if payload.granted:
            consent.granted_at = now
            consent.revoked_at = None
        else:
            consent.revoked_at = now

    db.commit()
    db.refresh(consent)
    log_audit_event(
        db=db,
        action="infant_consent_updated",
        resource_type="infant_consent",
        resource_id=str(infant.id),
        module="infant",
        actor=current_user,
        details={"consent_type": payload.consent_type, "granted": payload.granted},
        request=request,
    )
    return consent


@infants_router.get("/{infant_id}/shares", response_model=List[InfantShareOut])
def list_infant_shares(
    infant_id: int,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    _authorize_infant(infant_id, current_user, db, require_parent_owner=(current_user.role.name != ROLE_ADMIN))
    shares = db.query(InfantSessionShare).filter(InfantSessionShare.infant_id == infant_id).all()
    out = []
    for sh in shares:
        clin = db.query(User).options(joinedload(User.profile)).filter(User.id == sh.clinician_user_id).first()
        out.append(
            InfantShareOut(
                id=sh.id,
                infant_id=sh.infant_id,
                clinician_user_id=sh.clinician_user_id,
                clinician_name=clin.profile.full_name if (clin and clin.profile) else None,
                clinician_email=clin.email if clin else None,
                include_videos=sh.include_videos,
                is_revoked=sh.is_revoked,
                shared_at=sh.shared_at,
            )
        )
    return out


@infants_router.post("/{infant_id}/share", response_model=InfantShareOut)
def share_infant_with_clinician(
    infant_id: int,
    payload: InfantShareRequest,
    request: Request,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    infant = _authorize_infant(infant_id, current_user, db, require_parent_owner=(current_user.role.name != ROLE_ADMIN))
    clinician = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.profile))
        .filter(User.id == payload.clinician_user_id)
        .first()
    )
    if not clinician or not clinician.role or clinician.role.name != ROLE_INFANT_CLINICIAN:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Target user is not an Infant Clinician.")

    # Auto-record clinician_sharing consent on explicit share
    consent = (
        db.query(InfantConsent)
        .filter(InfantConsent.infant_id == infant.id, InfantConsent.consent_type == "clinician_sharing")
        .first()
    )
    if consent and not consent.granted:
        consent.granted = True
        consent.granted_at = datetime.now(timezone.utc)

    share = (
        db.query(InfantSessionShare)
        .filter(
            InfantSessionShare.infant_id == infant.id,
            InfantSessionShare.clinician_user_id == clinician.id,
        )
        .first()
    )
    if share:
        share.include_videos = payload.include_videos
        share.is_revoked = False
        share.revoked_at = None
        share.shared_at = datetime.now(timezone.utc)
    else:
        share = InfantSessionShare(
            infant_id=infant.id,
            parent_user_id=infant.parent_user_id,
            clinician_user_id=clinician.id,
            include_videos=payload.include_videos,
            is_revoked=False,
        )
        db.add(share)
    db.commit()
    db.refresh(share)

    create_notification(
        db=db,
        user_id=clinician.id,
        module="infant",
        category="infant_shared",
        title="Infant Record Shared for Clinical Review",
        message=f"Parent authorized access to developmental records for {infant.first_name}.",
        link=f"/infant/clinician/review/{infant.id}",
    )
    log_audit_event(
        db=db,
        action="infant_record_shared",
        resource_type="infant",
        resource_id=str(infant.id),
        module="infant",
        actor=current_user,
        details={"clinician_user_id": clinician.id, "include_videos": payload.include_videos},
        request=request,
    )

    return InfantShareOut(
        id=share.id,
        infant_id=share.infant_id,
        clinician_user_id=share.clinician_user_id,
        clinician_name=clinician.profile.full_name if clinician.profile else clinician.email,
        clinician_email=clinician.email,
        include_videos=share.include_videos,
        is_revoked=share.is_revoked,
        shared_at=share.shared_at,
    )


@infants_router.delete("/{infant_id}/share/{clinician_user_id}")
def revoke_infant_share(
    infant_id: int,
    clinician_user_id: int,
    request: Request,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    _authorize_infant(infant_id, current_user, db, require_parent_owner=(current_user.role.name != ROLE_ADMIN))
    share = (
        db.query(InfantSessionShare)
        .filter(
            InfantSessionShare.infant_id == infant_id,
            InfantSessionShare.clinician_user_id == clinician_user_id,
        )
        .first()
    )
    if not share:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Share not found.")
    share.is_revoked = True
    share.revoked_at = datetime.now(timezone.utc)
    db.commit()
    log_audit_event(
        db=db,
        action="infant_share_revoked",
        resource_type="infant",
        resource_id=str(infant_id),
        module="infant",
        actor=current_user,
        details={"clinician_user_id": clinician_user_id},
        request=request,
    )
    return {"message": "Clinician access revoked."}


# ---- /infants/development endpoints ----
@infants_dev_router.get("/{infant_id}", response_model=List[DevelopmentRecordOut])
def list_development_records(
    infant_id: int,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    _authorize_infant(infant_id, current_user, db)
    return (
        db.query(InfantDevelopmentRecord)
        .filter(InfantDevelopmentRecord.infant_id == infant_id)
        .order_by(InfantDevelopmentRecord.recorded_date.desc(), InfantDevelopmentRecord.id.desc())
        .all()
    )


@infants_dev_router.post("", response_model=DevelopmentRecordOut, status_code=status.HTTP_201_CREATED)
def create_development_record(
    payload: DevelopmentRecordCreate,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    infant = _authorize_infant(payload.infant_id, current_user, db)
    rec_date = payload.recorded_date or date.today()
    ages = compute_age_metrics(
        dob=infant.date_of_birth,
        reference_date=rec_date,
        gestational_age_weeks=infant.gestational_age_weeks,
        gestational_age_days=infant.gestational_age_days,
    )
    source_type = "clinician_entered" if current_user.role.name == ROLE_INFANT_CLINICIAN else "parent_entered"

    rec = InfantDevelopmentRecord(
        infant_id=infant.id,
        created_by_user_id=current_user.id,
        source_type=source_type,
        record_type=payload.record_type,
        domain=payload.domain,
        title=payload.title.strip(),
        status=payload.status,
        reference_criterion=payload.reference_criterion,
        reference_source=payload.reference_source or "Parent/Clinician Observation",
        corrected_age_months=ages["corrected_age_months"],
        chronological_age_months=ages["chronological_age_months"],
        notes=payload.notes.strip(),
        recorded_date=rec_date,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


# ---- /infants/growth endpoints ----
@infants_growth_router.get("/{infant_id}", response_model=List[GrowthRecordOut])
def list_growth_records(
    infant_id: int,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    _authorize_infant(infant_id, current_user, db)
    return (
        db.query(InfantGrowthRecord)
        .filter(InfantGrowthRecord.infant_id == infant_id)
        .order_by(InfantGrowthRecord.measured_date.asc())
        .all()
    )


@infants_growth_router.post("", response_model=GrowthRecordOut, status_code=status.HTTP_201_CREATED)
def create_growth_record(
    payload: GrowthRecordCreate,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    if payload.weight_kg is None and payload.length_cm is None and payload.head_circumference_cm is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one measurement (weight, length, or head circumference).",
        )
    infant = _authorize_infant(payload.infant_id, current_user, db)
    m_date = payload.measured_date or date.today()
    ages = compute_age_metrics(
        dob=infant.date_of_birth,
        reference_date=m_date,
        gestational_age_weeks=infant.gestational_age_weeks,
        gestational_age_days=infant.gestational_age_days,
    )
    rec = InfantGrowthRecord(
        infant_id=infant.id,
        created_by_user_id=current_user.id,
        measured_date=m_date,
        weight_kg=payload.weight_kg,
        length_cm=payload.length_cm,
        head_circumference_cm=payload.head_circumference_cm,
        corrected_age_months=ages["corrected_age_months"],
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


# ---- /infants/movement endpoints ----
@infants_movement_router.get("/{infant_id}", response_model=List[InfantMovementSessionOut])
def list_movement_sessions(
    infant_id: int,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    _authorize_infant(infant_id, current_user, db)
    sessions = (
        db.query(InfantMovementSession)
        .options(joinedload(InfantMovementSession.observations))
        .filter(InfantMovementSession.infant_id == infant_id)
        .order_by(InfantMovementSession.created_at.desc())
        .all()
    )
    return [_serialize_movement_session(s) for s in sessions]


@infants_movement_router.post("/submit", response_model=InfantMovementSessionOut, status_code=status.HTTP_201_CREATED)
def submit_infant_movement(
    payload: InfantMovementSubmit,
    request: Request,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    infant = _authorize_infant(payload.infant_id, current_user, db, require_parent_owner=(current_user.role.name != ROLE_ADMIN))

    cam_consent = (
        db.query(InfantConsent)
        .filter(
            InfantConsent.infant_id == infant.id,
            InfantConsent.consent_type == "camera_recording",
        )
        .first()
    )
    if not payload.consent_confirmed or not cam_consent or not cam_consent.granted:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Explicit parental consent for camera recording must be granted before submitting infant movement analysis.",
        )

    ages = compute_age_metrics(
        dob=infant.date_of_birth,
        gestational_age_weeks=infant.gestational_age_weeks,
        gestational_age_days=infant.gestational_age_days,
    )
    frames_raw = [{"t": f.t, "landmarks": [lm.model_dump() for lm in f.landmarks]} for f in payload.frames]
    result = analyze_infant_movement(
        frames=frames_raw,
        duration_seconds=payload.duration_seconds,
        posture_context=payload.posture_context,
        lighting_score=payload.lighting_score,
    )

    session = InfantMovementSession(
        infant_id=infant.id,
        recorded_by_user_id=current_user.id,
        consent_verified=True,
        posture_context=payload.posture_context,
        duration_seconds=payload.duration_seconds,
        frames_analyzed=len(frames_raw),
        reliable_frames=result["reliable_frames"],
        pose_model_used=result["pose_model_used"],
        suitability_status=result["suitability_status"],
        quality_score=result["quality_score"],
        inconclusive_reason=result["inconclusive_reason"],
        visibility_report=result["visibility_report"],
        measurements_json=result["measurements_json"],
        summary_text=result["summary_text"],
        video_retained=False,
        corrected_age_months=ages["corrected_age_months"],
    )
    db.add(session)
    db.flush()

    for obs in result["observations"]:
        db.add(InfantMovementObservation(session_id=session.id, source_type="ai_observation", **obs))

    db.commit()
    loaded = (
        db.query(InfantMovementSession)
        .options(joinedload(InfantMovementSession.observations))
        .filter(InfantMovementSession.id == session.id)
        .first()
    )
    log_audit_event(
        db=db,
        action="infant_movement_submitted",
        resource_type="infant_movement_session",
        resource_id=str(session.id),
        module="infant",
        actor=current_user,
        details={"infant_id": infant.id, "suitability": result["suitability_status"]},
        request=request,
    )
    return _serialize_movement_session(loaded)


@infants_movement_router.post("/sessions/{session_id}/video")
def upload_infant_video(
    session_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    session = db.query(InfantMovementSession).filter(InfantMovementSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Movement session not found.")
    infant = _authorize_infant(session.infant_id, current_user, db, require_parent_owner=(current_user.role.name != ROLE_ADMIN))

    retention_consent = (
        db.query(InfantConsent)
        .filter(
            InfantConsent.infant_id == infant.id,
            InfantConsent.consent_type == "video_retention",
            InfantConsent.granted == True,  # noqa: E712
        )
        .first()
    )
    if not retention_consent:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Explicit parental consent for video retention is required. Raw infant videos are not stored by default.",
        )

    key = save_private_video(file, "infant", infant.id)
    session.video_retained = True
    session.video_path = key
    db.commit()
    return {"message": "Infant video saved privately.", "video_retained": True}


@infants_movement_router.get("/sessions/{session_id}/video")
def get_infant_video(
    session_id: int,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    session = db.query(InfantMovementSession).filter(InfantMovementSession.id == session_id).first()
    if not session or not session.video_retained or not session.video_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Retained infant video not found.")
    _authorize_infant(session.infant_id, current_user, db)

    if current_user.role.name == ROLE_INFANT_CLINICIAN:
        share = (
            db.query(InfantSessionShare)
            .filter(
                InfantSessionShare.infant_id == session.infant_id,
                InfantSessionShare.clinician_user_id == current_user.id,
                InfantSessionShare.is_revoked == False,  # noqa: E712
                InfantSessionShare.include_videos == True,  # noqa: E712
            )
            .first()
        )
        if not share:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Parent has not authorized raw video viewing for this clinician.",
            )

    path = resolve_private_video(session.video_path)
    if not path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video file not found.")
    return FileResponse(path)


@infants_movement_router.delete("/sessions/{session_id}/video")
def delete_infant_video(
    session_id: int,
    request: Request,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    session = db.query(InfantMovementSession).filter(InfantMovementSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Movement session not found.")
    _authorize_infant(session.infant_id, current_user, db, require_parent_owner=(current_user.role.name != ROLE_ADMIN))
    delete_private_video(session.video_path)
    session.video_retained = False
    session.video_path = None
    db.commit()
    log_audit_event(
        db=db,
        action="infant_video_deleted",
        resource_type="infant_movement_session",
        resource_id=str(session_id),
        module="infant",
        actor=current_user,
        request=request,
    )
    return {"message": "Retained infant video deleted."}


# ---- /infants/screening endpoints ----
@infants_screening_router.get("/{infant_id}", response_model=List[ScreeningFlagOut])
def get_screening_flags(
    infant_id: int,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    _authorize_infant(infant_id, current_user, db)
    return (
        db.query(InfantScreeningFlag)
        .filter(InfantScreeningFlag.infant_id == infant_id)
        .order_by(InfantScreeningFlag.created_at.desc())
        .all()
    )


@infants_screening_router.post("/{infant_id}/run", response_model=List[ScreeningFlagOut])
def trigger_longitudinal_screening(
    infant_id: int,
    request: Request,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    infant = _authorize_infant(infant_id, current_user, db)
    dev_records = db.query(InfantDevelopmentRecord).filter(InfantDevelopmentRecord.infant_id == infant.id).all()
    mov_sessions = db.query(InfantMovementSession).filter(InfantMovementSession.infant_id == infant.id).all()
    clinical_assessments = db.query(InfantClinicalAssessment).filter(InfantClinicalAssessment.infant_id == infant.id).all()

    generated = run_longitudinal_screening(infant, dev_records, mov_sessions, clinical_assessments)

    # Refresh non-resolved automated flags while preserving clinician-reviewed history
    db.query(InfantScreeningFlag).filter(
        InfantScreeningFlag.infant_id == infant.id,
        InfantScreeningFlag.status == "open",
    ).delete()

    created_flags: List[InfantScreeningFlag] = []
    for f_data in generated:
        flag = InfantScreeningFlag(infant_id=infant.id, status="open", is_synthetic=False, **f_data)
        db.add(flag)
        created_flags.append(flag)
    db.commit()

    log_audit_event(
        db=db,
        action="infant_screening_executed",
        resource_type="infant",
        resource_id=str(infant.id),
        module="infant",
        actor=current_user,
        details={"flag_count": len(created_flags)},
        request=request,
    )
    return (
        db.query(InfantScreeningFlag)
        .filter(InfantScreeningFlag.infant_id == infant.id)
        .order_by(InfantScreeningFlag.created_at.desc())
        .all()
    )


# ---- /infants/clinical endpoints ----
@infants_clinical_router.get("/{infant_id}", response_model=List[ClinicalAssessmentOut])
def list_clinical_assessments(
    infant_id: int,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    _authorize_infant(infant_id, current_user, db)
    items = (
        db.query(InfantClinicalAssessment)
        .filter(InfantClinicalAssessment.infant_id == infant_id)
        .order_by(InfantClinicalAssessment.created_at.desc())
        .all()
    )
    out = []
    for item in items:
        clin = db.query(User).options(joinedload(User.profile)).filter(User.id == item.clinician_user_id).first()
        out.append(
            ClinicalAssessmentOut(
                id=item.id,
                infant_id=item.infant_id,
                clinician_user_id=item.clinician_user_id,
                clinician_name=clin.profile.full_name if (clin and clin.profile) else None,
                assessment_type=item.assessment_type,
                review_status=item.review_status,
                clinical_notes=item.clinical_notes,
                clinician_conclusion=item.clinician_conclusion,
                parent_summary=item.parent_summary,
                source_type=item.source_type,
                is_synthetic=item.is_synthetic,
                created_at=item.created_at,
            )
        )
    return out


@infants_clinical_router.post("", response_model=ClinicalAssessmentOut, status_code=status.HTTP_201_CREATED)
def create_clinical_assessment(
    payload: ClinicalAssessmentCreate,
    request: Request,
    current_user: User = Depends(require_roles(ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    infant = _authorize_infant(payload.infant_id, current_user, db)
    assessment = InfantClinicalAssessment(
        infant_id=infant.id,
        clinician_user_id=current_user.id,
        assessment_type=payload.assessment_type,
        review_status=payload.review_status,
        clinical_notes=payload.clinical_notes.strip(),
        clinician_conclusion=payload.clinician_conclusion.strip(),
        parent_summary=payload.parent_summary.strip(),
        source_type="clinician_entered",
    )
    db.add(assessment)

    # Mark open screening flags as reviewed
    db.query(InfantScreeningFlag).filter(
        InfantScreeningFlag.infant_id == infant.id,
        InfantScreeningFlag.status == "open",
    ).update({"status": "reviewed"})

    db.commit()
    db.refresh(assessment)

    create_notification(
        db=db,
        user_id=infant.parent_user_id,
        module="infant",
        category="clinician_feedback",
        title="New Clinician Feedback Available",
        message=f"A clinician recorded a developmental review for {infant.first_name}.",
        link=f"/infant/profiles/{infant.id}",
    )
    log_audit_event(
        db=db,
        action="infant_clinical_assessment_created",
        resource_type="infant_clinical_assessment",
        resource_id=str(assessment.id),
        module="infant",
        actor=current_user,
        details={"infant_id": infant.id},
        request=request,
    )

    return ClinicalAssessmentOut(
        id=assessment.id,
        infant_id=assessment.infant_id,
        clinician_user_id=assessment.clinician_user_id,
        clinician_name=current_user.profile.full_name if current_user.profile else current_user.email,
        assessment_type=assessment.assessment_type,
        review_status=assessment.review_status,
        clinical_notes=assessment.clinical_notes,
        clinician_conclusion=assessment.clinician_conclusion,
        parent_summary=assessment.parent_summary,
        source_type=assessment.source_type,
        is_synthetic=assessment.is_synthetic,
        created_at=assessment.created_at,
    )


# ---- /infants/referrals endpoints ----
@infants_referrals_router.get("/{infant_id}", response_model=List[ReferralOut])
def list_referrals(
    infant_id: int,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    _authorize_infant(infant_id, current_user, db)
    refs = (
        db.query(InfantReferral)
        .filter(InfantReferral.infant_id == infant_id)
        .order_by(InfantReferral.created_at.desc())
        .all()
    )
    out = []
    for r in refs:
        clin = db.query(User).options(joinedload(User.profile)).filter(User.id == r.clinician_user_id).first()
        out.append(
            ReferralOut(
                id=r.id,
                infant_id=r.infant_id,
                clinician_user_id=r.clinician_user_id,
                clinician_name=clin.profile.full_name if (clin and clin.profile) else None,
                specialty=r.specialty,
                urgency=r.urgency,
                reason=r.reason,
                status=r.status,
                provider_name=r.provider_name,
                notes=r.notes,
                is_synthetic=r.is_synthetic,
                created_at=r.created_at,
                updated_at=r.updated_at,
            )
        )
    return out


@infants_referrals_router.post("", response_model=ReferralOut, status_code=status.HTTP_201_CREATED)
def create_referral(
    payload: ReferralCreate,
    request: Request,
    current_user: User = Depends(require_roles(ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    infant = _authorize_infant(payload.infant_id, current_user, db)
    ref = InfantReferral(
        infant_id=infant.id,
        clinician_user_id=current_user.id,
        specialty=payload.specialty.strip(),
        urgency=payload.urgency,
        reason=payload.reason.strip(),
        status="pending",
        provider_name=payload.provider_name.strip() if payload.provider_name else None,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(ref)
    db.commit()
    db.refresh(ref)

    create_notification(
        db=db,
        user_id=infant.parent_user_id,
        module="infant",
        category="referral_created",
        title="New Specialist Referral Created",
        message=f"Referral to {ref.specialty} ({ref.urgency}) created for {infant.first_name}.",
        link=f"/infant/{infant.id}/referrals",
    )
    log_audit_event(
        db=db,
        action="infant_referral_created",
        resource_type="infant_referral",
        resource_id=str(ref.id),
        module="infant",
        actor=current_user,
        details={"infant_id": infant.id, "specialty": ref.specialty},
        request=request,
    )
    return ReferralOut(
        id=ref.id,
        infant_id=ref.infant_id,
        clinician_user_id=ref.clinician_user_id,
        clinician_name=current_user.profile.full_name if current_user.profile else current_user.email,
        specialty=ref.specialty,
        urgency=ref.urgency,
        reason=ref.reason,
        status=ref.status,
        provider_name=ref.provider_name,
        notes=ref.notes,
        is_synthetic=ref.is_synthetic,
        created_at=ref.created_at,
        updated_at=ref.updated_at,
    )


@infants_referrals_router.patch("/{referral_id}", response_model=ReferralOut)
def update_referral_status(
    referral_id: int,
    payload: ReferralStatusUpdate,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    ref = db.query(InfantReferral).filter(InfantReferral.id == referral_id).first()
    if not ref:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Referral not found.")
    infant = _authorize_infant(ref.infant_id, current_user, db)
    ref.status = payload.status
    if payload.notes is not None:
        ref.notes = payload.notes.strip()
    db.commit()
    db.refresh(ref)

    create_notification(
        db=db,
        user_id=infant.parent_user_id,
        module="infant",
        category="referral_status",
        title="Referral Status Updated",
        message=f"Referral to {ref.specialty} for {infant.first_name} is now '{ref.status}'.",
        link=f"/infant/{infant.id}/referrals",
    )
    return ReferralOut(
        id=ref.id,
        infant_id=ref.infant_id,
        clinician_user_id=ref.clinician_user_id,
        clinician_name=None,
        specialty=ref.specialty,
        urgency=ref.urgency,
        reason=ref.reason,
        status=ref.status,
        provider_name=ref.provider_name,
        notes=ref.notes,
        is_synthetic=ref.is_synthetic,
        created_at=ref.created_at,
        updated_at=ref.updated_at,
    )


# ---- /infants/followups endpoints ----
@infants_followups_router.get("/{infant_id}", response_model=List[FollowupOut])
def list_followups(
    infant_id: int,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    _authorize_infant(infant_id, current_user, db)
    return (
        db.query(InfantFollowup)
        .filter(InfantFollowup.infant_id == infant_id)
        .order_by(InfantFollowup.due_date.asc())
        .all()
    )


@infants_followups_router.post("", response_model=FollowupOut, status_code=status.HTTP_201_CREATED)
def create_followup(
    payload: FollowupCreate,
    current_user: User = Depends(require_roles(ROLE_INFANT_CLINICIAN, ROLE_PARENT, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    infant = _authorize_infant(payload.infant_id, current_user, db)
    fu = InfantFollowup(
        infant_id=infant.id,
        assigned_by_user_id=current_user.id,
        title=payload.title.strip(),
        due_date=payload.due_date,
        status="scheduled",
        instructions=payload.instructions.strip(),
    )
    db.add(fu)
    db.commit()
    db.refresh(fu)

    create_notification(
        db=db,
        user_id=infant.parent_user_id,
        module="infant",
        category="followup_scheduled",
        title="Follow-Up Scheduled",
        message=f"'{fu.title}' scheduled for {fu.due_date.isoformat()} ({infant.first_name}).",
        link=f"/infant/{infant.id}/followups",
    )
    return fu


@infants_followups_router.patch("/{followup_id}", response_model=FollowupOut)
def update_followup(
    followup_id: int,
    payload: FollowupStatusUpdate,
    current_user: User = Depends(require_roles(ROLE_PARENT, ROLE_INFANT_CLINICIAN, ROLE_ADMIN)),
    db: Session = Depends(get_db),
):
    fu = db.query(InfantFollowup).filter(InfantFollowup.id == followup_id).first()
    if not fu:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Follow-up not found.")
    _authorize_infant(fu.infant_id, current_user, db)
    fu.status = payload.status
    if payload.due_date is not None:
        fu.due_date = payload.due_date
    if payload.instructions is not None:
        fu.instructions = payload.instructions.strip()
    db.commit()
    db.refresh(fu)
    return fu
