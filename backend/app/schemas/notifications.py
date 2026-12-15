"""Schemas for notifications."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class NotificationOut(BaseModel):
    id: int
    module: str
    category: str
    title: str
    message: str
    link: Optional[str] = None
    is_read: bool
    is_synthetic: bool
    created_at: datetime
