"""Infant Development Monitoring ORM models (strictly separated from Sports models)."""
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.database.base import Base
from app.models.user import utcnow


class Infant(Base):
    __tablename__ = "infants"

    id = Column(Integer, primary_key=True, index=True)
    parent_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    first_name = Column(String(100), nullable=False)
    date_of_birth = Column(Date, nullable=False)
    sex = Column(String(20), nullable=True)
    gestational_age_weeks = Column(Integer, nullable=True)
    gestational_age_days = Column(Integer, nullable=True, default=0)
    birth_weight_grams = Column(Integer, nullable=True)
    birth_history_notes = Column(Text, nullable=True)
    is_synthetic = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    parent = relationship("User", back_populates="infants", foreign_keys=[parent_user_id])
    development_records = relationship("InfantDevelopmentRecord", back_populates="infant", cascade="all, delete-orphan")
    growth_records = relationship("InfantGrowthRecord", back_populates="infant", cascade="all, delete-orphan")
    movement_sessions = relationship("InfantMovementSession", back_populates="infant", cascade="all, delete-orphan")
    screening_flags = relationship("InfantScreeningFlag", back_populates="infant", cascade="all, delete-orphan")
    clinical_assessments = relationship("InfantClinicalAssessment", back_populates="infant", cascade="all, delete-orphan")
    referrals = relationship("InfantReferral", back_populates="infant", cascade="all, delete-orphan")
    followups = relationship("InfantFollowup", back_populates="infant", cascade="all, delete-orphan")
    consents = relationship("InfantConsent", back_populates="infant", cascade="all, delete-orphan")
    shares = relationship("InfantSessionShare", back_populates="infant", cascade="all, delete-orphan")


class InfantDevelopmentRecord(Base):
    __tablename__ = "infant_development_records"
    __table_args__ = (
        Index("ix_infant_dev_infant_date", "infant_id", "recorded_date"),
    )

    id = Column(Integer, primary_key=True, index=True)
    infant_id = Column(Integer, ForeignKey("infants.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    source_type = Column(String(30), nullable=False, default="parent_entered")  # parent_entered | clinician_entered
    record_type = Column(String(50), nullable=False)  # milestone | parent_observation | motor_note
    domain = Column(String(50), nullable=False, default="gross_motor")  # gross_motor | fine_motor | communication | social
    title = Column(String(200), nullable=False)
    status = Column(String(40), nullable=False, default="observed")  # observed | emerging | not_yet_observed | concern_noted
    reference_criterion = Column(String(200), nullable=True)
    reference_source = Column(String(200), nullable=True)
    corrected_age_months = Column(Float, nullable=True)
    chronological_age_months = Column(Float, nullable=True)
    notes = Column(Text, nullable=False, default="")
    recorded_date = Column(Date, nullable=False)
    is_synthetic = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    infant = relationship("Infant", back_populates="development_records")


class InfantGrowthRecord(Base):
    __tablename__ = "infant_growth_records"
    __table_args__ = (
        Index("ix_infant_growth_infant_date", "infant_id", "measured_date"),
    )

    id = Column(Integer, primary_key=True, index=True)
    infant_id = Column(Integer, ForeignKey("infants.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    measured_date = Column(Date, nullable=False)
    weight_kg = Column(Float, nullable=True)
    length_cm = Column(Float, nullable=True)
    head_circumference_cm = Column(Float, nullable=True)
    corrected_age_months = Column(Float, nullable=True)
    notes = Column(Text, nullable=True)
    is_synthetic = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    infant = relationship("Infant", back_populates="growth_records")


class InfantMovementSession(Base):
    __tablename__ = "infant_movement_sessions"
    __table_args__ = (
        Index("ix_infant_mov_infant_created", "infant_id", "created_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    infant_id = Column(Integer, ForeignKey("infants.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    consent_verified = Column(Boolean, default=False, nullable=False)
    posture_context = Column(String(60), nullable=False, default="supine_awake")
    duration_seconds = Column(Float, nullable=False, default=0.0)
    frames_analyzed = Column(Integer, nullable=False, default=0)
    reliable_frames = Column(Integer, nullable=False, default=0)
    pose_model_used = Column(String(120), nullable=False, default="MediaPipe PoseLandmarker (adult-trained suitability-gated)")
    suitability_status = Column(String(40), nullable=False, default="inconclusive")  # reliable_partial | inconclusive | insufficient_quality
    quality_score = Column(Float, nullable=False, default=0.0)
    inconclusive_reason = Column(Text, nullable=True)
    visibility_report = Column(JSON, nullable=False, default=dict)
    measurements_json = Column(JSON, nullable=False, default=dict)
    summary_text = Column(Text, nullable=False, default="")
    video_retained = Column(Boolean, default=False, nullable=False)
    video_path = Column(String(255), nullable=True)
    corrected_age_months = Column(Float, nullable=True)
    is_synthetic = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    infant = relationship("Infant", back_populates="movement_sessions")
    observations = relationship("InfantMovementObservation", back_populates="session", cascade="all, delete-orphan")


class InfantMovementObservation(Base):
    __tablename__ = "infant_movement_observations"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("infant_movement_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    source_type = Column(String(30), nullable=False, default="ai_observation")
    domain = Column(String(60), nullable=False)  # limb_movement | variability | symmetry | quality
    observation_text = Column(Text, nullable=False)
    supporting_metrics = Column(JSON, nullable=False, default=dict)
    confidence_note = Column(String(200), nullable=False)
    limitation_note = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    session = relationship("InfantMovementSession", back_populates="observations")


class InfantScreeningFlag(Base):
    __tablename__ = "infant_screening_flags"

    id = Column(Integer, primary_key=True, index=True)
    infant_id = Column(Integer, ForeignKey("infants.id", ondelete="CASCADE"), nullable=False, index=True)
    flag_code = Column(String(80), nullable=False)
    severity = Column(String(30), nullable=False, default="watch")  # info | watch | clinician_review_suggested
    title = Column(String(200), nullable=False)
    what_observed = Column(Text, nullable=False)
    contributing_records = Column(JSON, nullable=False, default=list)
    contributing_dates = Column(JSON, nullable=False, default=list)
    supporting_evidence = Column(Text, nullable=False)
    confidence_note = Column(String(200), nullable=False)
    data_quality_limitations = Column(Text, nullable=False)
    why_review_appropriate = Column(Text, nullable=False)
    status = Column(String(30), nullable=False, default="open")  # open | reviewed | resolved
    is_synthetic = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    infant = relationship("Infant", back_populates="screening_flags")


class InfantClinicalAssessment(Base):
    __tablename__ = "infant_clinical_assessments"

    id = Column(Integer, primary_key=True, index=True)
    infant_id = Column(Integer, ForeignKey("infants.id", ondelete="CASCADE"), nullable=False, index=True)
    clinician_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    assessment_type = Column(String(80), nullable=False, default="developmental_review")
    review_status = Column(String(40), nullable=False, default="reviewed")  # pending | in_review | reviewed | follow_up_scheduled
    clinical_notes = Column(Text, nullable=False)
    clinician_conclusion = Column(Text, nullable=False)
    parent_summary = Column(Text, nullable=False)
    source_type = Column(String(30), nullable=False, default="clinician_entered")
    is_synthetic = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    infant = relationship("Infant", back_populates="clinical_assessments")


class InfantReferral(Base):
    __tablename__ = "infant_referrals"

    id = Column(Integer, primary_key=True, index=True)
    infant_id = Column(Integer, ForeignKey("infants.id", ondelete="CASCADE"), nullable=False, index=True)
    clinician_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    specialty = Column(String(120), nullable=False)  # Paediatric Neurology | Early Intervention Physiotherapy | General Paediatrics
    urgency = Column(String(40), nullable=False, default="routine")  # routine | priority | urgent
    reason = Column(Text, nullable=False)
    status = Column(String(40), nullable=False, default="pending")  # pending | scheduled | completed | cancelled
    provider_name = Column(String(150), nullable=True)
    notes = Column(Text, nullable=True)
    is_synthetic = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    infant = relationship("Infant", back_populates="referrals")


class InfantFollowup(Base):
    __tablename__ = "infant_followups"

    id = Column(Integer, primary_key=True, index=True)
    infant_id = Column(Integer, ForeignKey("infants.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(200), nullable=False)
    due_date = Column(Date, nullable=False)
    status = Column(String(40), nullable=False, default="scheduled")  # scheduled | completed | missed | rescheduled
    instructions = Column(Text, nullable=False, default="")
    is_synthetic = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    infant = relationship("Infant", back_populates="followups")


class InfantConsent(Base):
    __tablename__ = "infant_consents"

    id = Column(Integer, primary_key=True, index=True)
    infant_id = Column(Integer, ForeignKey("infants.id", ondelete="CASCADE"), nullable=False, index=True)
    parent_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    consent_type = Column(String(60), nullable=False)  # camera_recording | video_retention | clinician_sharing
    granted = Column(Boolean, default=False, nullable=False)
    consent_text_version = Column(String(40), nullable=False, default="v1.0")
    granted_at = Column(DateTime(timezone=True), nullable=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    infant = relationship("Infant", back_populates="consents")


class InfantSessionShare(Base):
    __tablename__ = "infant_session_shares"
    __table_args__ = (
        UniqueConstraint("infant_id", "clinician_user_id", name="uq_infant_share_clinician"),
    )

    id = Column(Integer, primary_key=True, index=True)
    infant_id = Column(Integer, ForeignKey("infants.id", ondelete="CASCADE"), nullable=False, index=True)
    parent_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    clinician_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    include_videos = Column(Boolean, default=False, nullable=False)
    is_revoked = Column(Boolean, default=False, nullable=False)
    shared_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)

    infant = relationship("Infant", back_populates="shares")
