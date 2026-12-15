"""Sports Movement Analysis ORM models."""
from sqlalchemy import (
    Boolean,
    Column,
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


class SportsSession(Base):
    __tablename__ = "sports_sessions"
    __table_args__ = (
        Index("ix_sports_sessions_user_exercise", "user_id", "exercise_slug", "created_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    exercise_slug = Column(String(40), nullable=False, index=True)  # squat | lunge | pushup
    camera_view = Column(String(40), nullable=False, default="front")
    status = Column(String(40), nullable=False, default="completed")  # completed | rejected_low_quality
    quality_score = Column(Float, nullable=False, default=0.0)
    quality_label = Column(String(40), nullable=False, default="unverified")  # good | moderate | insufficient
    rejection_reason = Column(Text, nullable=True)
    rep_count = Column(Integer, nullable=True)
    rep_counting_reliable = Column(Boolean, default=False, nullable=False)
    duration_seconds = Column(Float, nullable=False, default=0.0)
    frames_analyzed = Column(Integer, nullable=False, default=0)
    valid_pose_frames = Column(Integer, nullable=False, default=0)
    summary_text = Column(Text, nullable=False, default="")
    correction_cues = Column(JSON, nullable=False, default=list)
    key_frames = Column(JSON, nullable=False, default=list)
    quality_details = Column(JSON, nullable=False, default=dict)
    video_retained = Column(Boolean, default=False, nullable=False)
    video_path = Column(String(255), nullable=True)
    is_synthetic = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    user = relationship("User", back_populates="sports_sessions")
    metrics = relationship("SportsMetric", back_populates="session", cascade="all, delete-orphan")
    observations = relationship("SportsObservation", back_populates="session", cascade="all, delete-orphan")
    shares = relationship("SportsSessionShare", back_populates="session", cascade="all, delete-orphan")
    reviews = relationship("SportsReview", back_populates="session", cascade="all, delete-orphan")


class SportsMetric(Base):
    __tablename__ = "sports_metrics"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sports_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    metric_key = Column(String(80), nullable=False, index=True)
    label = Column(String(120), nullable=False)
    value = Column(Float, nullable=True)
    unit = Column(String(30), nullable=False, default="deg")
    confidence = Column(Float, nullable=False, default=0.0)
    is_measurable = Column(Boolean, default=True, nullable=False)
    interpretation = Column(Text, nullable=False, default="")
    reference_note = Column(Text, nullable=True)

    session = relationship("SportsSession", back_populates="metrics")


class SportsObservation(Base):
    __tablename__ = "sports_observations"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sports_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(80), nullable=False)
    severity = Column(String(30), nullable=False, default="info")  # info | watch | attention
    finding = Column(Text, nullable=False)
    measured_evidence = Column(Text, nullable=False)
    explanation = Column(Text, nullable=False)
    correction_cue = Column(Text, nullable=False)
    confidence = Column(Float, nullable=False, default=0.0)
    recommend_physio_review = Column(Boolean, default=False, nullable=False)

    session = relationship("SportsSession", back_populates="observations")


class SportsSessionShare(Base):
    __tablename__ = "sports_session_shares"
    __table_args__ = (
        UniqueConstraint("session_id", "physio_user_id", name="uq_sports_share_session_physio"),
    )

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sports_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    owner_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    physio_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    explicit_permission = Column(Boolean, default=True, nullable=False)
    user_note = Column(Text, nullable=True)
    is_revoked = Column(Boolean, default=False, nullable=False)
    shared_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)

    session = relationship("SportsSession", back_populates="shares")


class SportsReview(Base):
    __tablename__ = "sports_reviews"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sports_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    physio_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    review_status = Column(String(40), nullable=False, default="in_review")  # pending | in_review | reviewed | follow_up_recommended
    professional_notes = Column(Text, nullable=False)
    user_feedback = Column(Text, nullable=False)
    recommended_cues = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    session = relationship("SportsSession", back_populates="reviews")


class SportsGoal(Base):
    __tablename__ = "sports_goals"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    exercise_slug = Column(String(40), nullable=False)
    title = Column(String(160), nullable=False)
    target_metric_key = Column(String(80), nullable=True)
    target_description = Column(Text, nullable=False)
    status = Column(String(30), nullable=False, default="active")  # active | achieved | archived
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="sports_goals")
