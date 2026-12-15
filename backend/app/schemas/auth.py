"""Pydantic schemas for authentication."""
from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


PublicRoleLiteral = Literal[
    "sports_user",
    "parent",
    "sports_physio",
    "infant_clinician",
]


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    role: PublicRoleLiteral = "sports_user"
    organization: Optional[str] = Field(default=None, max_length=150)
    credentials: Optional[str] = Field(default=None, max_length=150)

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Password must include at least one letter and one number.")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserSummary(BaseModel):
    id: int
    email: str
    role: str
    role_display: str
    full_name: str
    is_demo: bool
    onboarding_completed: bool
    preferred_module: str
    allow_local_analytics: bool
    allow_video_retention: bool
    organization: Optional[str] = None
    credentials: Optional[str] = None
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserSummary


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("New password must include at least one letter and one number.")
        return v


class OnboardingRequest(BaseModel):
    role: Optional[PublicRoleLiteral] = None
    preferred_module: Literal["auto", "sports", "infant"] = "auto"
    organization: Optional[str] = Field(default=None, max_length=150)
    credentials: Optional[str] = Field(default=None, max_length=150)
    bio: Optional[str] = Field(default=None, max_length=500)
