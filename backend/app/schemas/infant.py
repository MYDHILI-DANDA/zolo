"""Pydantic schemas for Infant Development Monitoring module."""
from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field
from app.schemas.sports import PoseFrameInput


class InfantCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    date_of_birth: date
    sex: Optional[Literal["female", "male", "unspecified"]] = "unspecified"
    gestational_age_weeks: Optional[int] = Field(default=None, ge=20, le=44)
    gestational_age_days: Optional[int] = Field(default=0, ge=0, le=6)
    birth_weight_grams: Optional[int] = Field(default=None, ge=300, le=6500)
    birth_history_notes: Optional[str] = Field(default=None, max_length=2000)


class InfantUpdate(BaseModel):
    first_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    date_of_birth: Optional[date] = None
    sex: Optional[Literal["female", "male", "unspecified"]] = None
    gestational_age_weeks: Optional[int] = Field(default=None, ge=20, le=44)
    gestational_age_days: Optional[int] = Field(default=None, ge=0, le=6)
    birth_weight_grams: Optional[int] = Field(default=None, ge=300, le=6500)
    birth_history_notes: Optional[str] = Field(default=None, max_length=2000)


class InfantOut(BaseModel):
    id: int
    parent_user_id: int
    parent_name: Optional[str] = None
    first_name: str
    date_of_birth: date
    sex: Optional[str] = None
    gestational_age_weeks: Optional[int] = None
    gestational_age_days: Optional[int] = None
    birth_weight_grams: Optional[int] = None
    birth_history_notes: Optional[str] = None
    chronological_age_months: float
    corrected_age_months: float
    is_preterm: bool
    correction_applied: bool
    is_synthetic: bool
    created_at: datetime


class ConsentUpdateRequest(BaseModel):
    consent_type: Literal["camera_recording", "video_retention", "clinician_sharing"]
    granted: bool


class ConsentOut(BaseModel):
    id: int
    infant_id: int
    consent_type: str
    granted: bool
    consent_text_version: str
    granted_at: Optional[datetime] = None
    revoked_at: Optional[datetime] = None
    updated_at: datetime


class InfantShareRequest(BaseModel):
    clinician_user_id: int
    include_videos: bool = False


class InfantShareOut(BaseModel):
    id: int
    infant_id: int
    clinician_user_id: int
    clinician_name: Optional[str] = None
    clinician_email: Optional[str] = None
    include_videos: bool
    is_revoked: bool
    shared_at: datetime


class DevelopmentRecordCreate(BaseModel):
    infant_id: int
    record_type: Literal["milestone", "parent_observation", "motor_note"] = "milestone"
    domain: Literal["gross_motor", "fine_motor", "communication", "social"] = "gross_motor"
    title: str = Field(min_length=2, max_length=200)
    status: Literal["observed", "emerging", "not_yet_observed", "concern_noted"] = "observed"
    reference_criterion: Optional[str] = Field(default=None, max_length=200)
    reference_source: Optional[str] = Field(default=None, max_length=200)
    notes: str = Field(default="", max_length=2000)
    recorded_date: Optional[date] = None


class DevelopmentRecordOut(BaseModel):
    id: int
    infant_id: int
    source_type: str
    record_type: str
    domain: str
    title: str
    status: str
    reference_criterion: Optional[str] = None
    reference_source: Optional[str] = None
    corrected_age_months: Optional[float] = None
    chronological_age_months: Optional[float] = None
    notes: str
    recorded_date: date
    is_synthetic: bool
    created_at: datetime


class GrowthRecordCreate(BaseModel):
    infant_id: int
    measured_date: Optional[date] = None
    weight_kg: Optional[float] = Field(default=None, ge=0.3, le=30.0)
    length_cm: Optional[float] = Field(default=None, ge=25.0, le=120.0)
    head_circumference_cm: Optional[float] = Field(default=None, ge=20.0, le=60.0)
    notes: Optional[str] = Field(default=None, max_length=1000)


class GrowthRecordOut(BaseModel):
    id: int
    infant_id: int
    measured_date: date
    weight_kg: Optional[float] = None
    length_cm: Optional[float] = None
    head_circumference_cm: Optional[float] = None
    corrected_age_months: Optional[float] = None
    notes: Optional[str] = None
    is_synthetic: bool
    created_at: datetime


class InfantMovementSubmit(BaseModel):
    infant_id: int
    consent_confirmed: bool = False
    posture_context: Literal["supine_awake", "prone_tummy_time", "supported_sitting"] = "supine_awake"
    duration_seconds: float = Field(default=0.0, ge=0.0, le=180.0)
    lighting_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    frames: List[PoseFrameInput] = Field(default_factory=list)


class InfantMovementObservationOut(BaseModel):
    id: int
    source_type: str
    domain: str
    observation_text: str
    supporting_metrics: Dict[str, Any]
    confidence_note: str
    limitation_note: str


class InfantMovementSessionOut(BaseModel):
    id: int
    infant_id: int
    consent_verified: bool
    posture_context: str
    duration_seconds: float
    frames_analyzed: int
    reliable_frames: int
    pose_model_used: str
    suitability_status: str
    quality_score: float
    inconclusive_reason: Optional[str] = None
    visibility_report: Dict[str, Any]
    measurements_json: Dict[str, Any]
    summary_text: str
    video_retained: bool
    corrected_age_months: Optional[float] = None
    is_synthetic: bool
    created_at: datetime
    observations: List[InfantMovementObservationOut] = []


class ScreeningFlagOut(BaseModel):
    id: int
    infant_id: int
    flag_code: str
    severity: str
    title: str
    what_observed: str
    contributing_records: List[str]
    contributing_dates: List[str]
    supporting_evidence: str
    confidence_note: str
    data_quality_limitations: str
    why_review_appropriate: str
    status: str
    is_synthetic: bool
    created_at: datetime


class ClinicalAssessmentCreate(BaseModel):
    infant_id: int
    assessment_type: str = Field(default="developmental_review", max_length=80)
    review_status: Literal["pending", "in_review", "reviewed", "follow_up_scheduled"] = "reviewed"
    clinical_notes: str = Field(min_length=5, max_length=4000)
    clinician_conclusion: str = Field(min_length=5, max_length=2000)
    parent_summary: str = Field(min_length=5, max_length=2000)


class ClinicalAssessmentOut(BaseModel):
    id: int
    infant_id: int
    clinician_user_id: Optional[int] = None
    clinician_name: Optional[str] = None
    assessment_type: str
    review_status: str
    clinical_notes: str
    clinician_conclusion: str
    parent_summary: str
    source_type: str
    is_synthetic: bool
    created_at: datetime


class ReferralCreate(BaseModel):
    infant_id: int
    specialty: str = Field(min_length=2, max_length=120)
    urgency: Literal["routine", "priority", "urgent"] = "routine"
    reason: str = Field(min_length=5, max_length=2000)
    provider_name: Optional[str] = Field(default=None, max_length=150)
    notes: Optional[str] = Field(default=None, max_length=1000)


class ReferralStatusUpdate(BaseModel):
    status: Literal["pending", "scheduled", "completed", "cancelled"]
    notes: Optional[str] = Field(default=None, max_length=1000)


class ReferralOut(BaseModel):
    id: int
    infant_id: int
    clinician_user_id: Optional[int] = None
    clinician_name: Optional[str] = None
    specialty: str
    urgency: str
    reason: str
    status: str
    provider_name: Optional[str] = None
    notes: Optional[str] = None
    is_synthetic: bool
    created_at: datetime
    updated_at: datetime


class FollowupCreate(BaseModel):
    infant_id: int
    title: str = Field(min_length=3, max_length=200)
    due_date: date
    instructions: str = Field(default="", max_length=2000)


class FollowupStatusUpdate(BaseModel):
    status: Literal["scheduled", "completed", "missed", "rescheduled"]
    due_date: Optional[date] = None
    instructions: Optional[str] = Field(default=None, max_length=2000)


class FollowupOut(BaseModel):
    id: int
    infant_id: int
    assigned_by_user_id: Optional[int] = None
    title: str
    due_date: date
    status: str
    instructions: str
    is_synthetic: bool
    created_at: datetime
    updated_at: datetime
