"""Pydantic schemas for Sports Movement Analysis module."""
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class LandmarkPoint(BaseModel):
    x: float
    y: float
    z: Optional[float] = 0.0
    visibility: float = Field(default=0.0, ge=0.0, le=1.0)


class PoseFrameInput(BaseModel):
    t: float = 0.0
    landmarks: List[LandmarkPoint]


class SportsAnalysisSubmit(BaseModel):
    exercise_slug: Literal["squat", "lunge", "pushup"]
    camera_view: Literal["front", "side"] = "front"
    duration_seconds: float = Field(default=0.0, ge=0.0, le=300.0)
    lighting_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    frames: List[PoseFrameInput] = Field(default_factory=list)


class SportsMetricOut(BaseModel):
    id: int
    metric_key: str
    label: str
    value: Optional[float] = None
    unit: str
    confidence: float
    is_measurable: bool
    interpretation: str
    reference_note: Optional[str] = None


class SportsObservationOut(BaseModel):
    id: int
    category: str
    severity: str
    finding: str
    measured_evidence: str
    explanation: str
    correction_cue: str
    confidence: float
    recommend_physio_review: bool


class SportsReviewOut(BaseModel):
    id: int
    session_id: int
    physio_user_id: int
    physio_name: Optional[str] = None
    review_status: str
    professional_notes: str
    user_feedback: str
    recommended_cues: List[str]
    created_at: datetime
    updated_at: datetime


class SportsSessionShareOut(BaseModel):
    id: int
    session_id: int
    physio_user_id: int
    physio_name: Optional[str] = None
    physio_email: Optional[str] = None
    explicit_permission: bool
    user_note: Optional[str] = None
    is_revoked: bool
    shared_at: datetime


class SportsSessionOut(BaseModel):
    id: int
    user_id: int
    owner_name: Optional[str] = None
    exercise_slug: str
    camera_view: str
    status: str
    quality_score: float
    quality_label: str
    rejection_reason: Optional[str] = None
    rep_count: Optional[int] = None
    rep_counting_reliable: bool
    duration_seconds: float
    frames_analyzed: int
    valid_pose_frames: int
    summary_text: str
    correction_cues: List[str]
    key_frames: List[Dict[str, Any]]
    quality_details: Dict[str, Any]
    video_retained: bool
    is_synthetic: bool
    created_at: datetime
    metrics: List[SportsMetricOut] = []
    observations: List[SportsObservationOut] = []
    shares: List[SportsSessionShareOut] = []
    reviews: List[SportsReviewOut] = []


class ShareSessionRequest(BaseModel):
    physio_user_id: int
    explicit_permission: bool = True
    user_note: Optional[str] = Field(default=None, max_length=500)


class PhysioReviewCreateRequest(BaseModel):
    review_status: Literal["pending", "in_review", "reviewed", "follow_up_recommended"] = "reviewed"
    professional_notes: str = Field(min_length=5, max_length=3000)
    user_feedback: str = Field(min_length=5, max_length=2000)
    recommended_cues: List[str] = Field(default_factory=list)


class SportsGoalCreate(BaseModel):
    exercise_slug: Literal["squat", "lunge", "pushup"]
    title: str = Field(min_length=3, max_length=160)
    target_metric_key: Optional[str] = None
    target_description: str = Field(min_length=5, max_length=500)


class SportsGoalUpdate(BaseModel):
    status: Literal["active", "achieved", "archived"]


class SportsGoalOut(BaseModel):
    id: int
    exercise_slug: str
    title: str
    target_metric_key: Optional[str] = None
    target_description: str
    status: str
    created_at: datetime
    updated_at: datetime
