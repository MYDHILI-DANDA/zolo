"""Schemas for privacy settings and audit logs."""
from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel


class PrivacySettingsUpdate(BaseModel):
    allow_local_analytics: Optional[bool] = None
    allow_video_retention: Optional[bool] = None


class PrivacySettingsOut(BaseModel):
    allow_local_analytics: bool
    allow_video_retention: bool
    retained_sports_videos: int
    retained_infant_videos: int


class AuditLogOut(BaseModel):
    id: int
    actor_user_id: Optional[int] = None
    actor_email: Optional[str] = None
    actor_role: Optional[str] = None
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    module: str
    details: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    created_at: datetime
