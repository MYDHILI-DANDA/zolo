"""Pydantic schemas for user profiles and specialist lookup."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=50)
    organization: Optional[str] = Field(default=None, max_length=150)
    credentials: Optional[str] = Field(default=None, max_length=150)
    bio: Optional[str] = Field(default=None, max_length=500)
    preferred_module: Optional[str] = Field(default=None, max_length=30)


class UserProfileResponse(BaseModel):
    id: int
    email: str
    role: str
    role_display: str
    full_name: str
    phone: Optional[str] = None
    organization: Optional[str] = None
    credentials: Optional[str] = None
    bio: Optional[str] = None
    preferred_module: str
    allow_local_analytics: bool
    allow_video_retention: bool
    is_demo: bool
    onboarding_completed: bool
    created_at: datetime


class SpecialistLookupItem(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    organization: Optional[str] = None
    credentials: Optional[str] = None
